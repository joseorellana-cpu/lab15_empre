"""Serializers of the orders.

The client sends only WHAT it wants ({product_id, quantity}). The server decides the price (from the catalog, not
from the client), computes the total, checks and discounts the stock, and answers with the created order.
"""
from collections import OrderedDict

from django.db import transaction
from django.db.models import F
from rest_framework import serializers

from catalog.models import Product

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    product = serializers.SerializerMethodField()
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "product", "quantity", "unit_price", "subtotal"]

    def get_product(self, item):
        return {"id": item.product_id, "name": item.product.name}


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Order
        fields = ["id", "created_at", "status", "status_display", "total", "items"]


class OrderLineInputSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, error_messages={"min_value": "La cantidad mínima es 1."})


class OrderCreateSerializer(serializers.Serializer):
    """Only `items` is read. Any `total` or `unit_price` the client sends is ignored: the server recalculates
    with the prices of the database (step 8)."""

    items = OrderLineInputSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("El pedido no tiene líneas.")
        merged = OrderedDict()
        for line in items:  # the same product twice becomes one line
            merged[line["product_id"]] = merged.get(line["product_id"], 0) + line["quantity"]
        return [{"product_id": pid, "quantity": qty} for pid, qty in merged.items()]

    def create(self, validated_data):
        user = self.context["request"].user
        lines = validated_data["items"]
        with transaction.atomic():
            # Lock the rows of these products until the order is saved: two orders for the last unit cannot both pass.
            ids = [line["product_id"] for line in lines]
            products = {p.id: p for p in Product.objects.select_for_update().filter(id__in=ids)}
            missing = [pid for pid in ids if pid not in products]
            if missing:
                raise serializers.ValidationError({"detail": f"El producto {missing[0]} no existe."})

            order = Order.objects.create(user=user)
            total = 0
            for line in lines:
                product = products[line["product_id"]]
                # Conditional UPDATE: it only discounts if there is enough stock at this very moment.
                updated = Product.objects.filter(id=product.id, stock__gte=line["quantity"]).update(
                    stock=F("stock") - line["quantity"]
                )
                if not updated:
                    product.refresh_from_db(fields=["stock"])
                    raise serializers.ValidationError(
                        {"detail": f"No hay stock suficiente de «{product.name}»: quedan {product.stock} y pediste {line['quantity']}."}
                    )
                OrderItem.objects.create(order=order, product=product, quantity=line["quantity"], unit_price=product.price)
                total += product.price * line["quantity"]
            order.total = total
            order.save(update_fields=["total"])
        return order
