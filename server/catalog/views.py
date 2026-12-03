"""ViewSets of the catalog."""
from django.db.models import ProtectedError
from rest_framework import permissions, status, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class IsStaffOrReadOnly(permissions.BasePermission):
    """Anyone can read the catalog (no token needed); only the store staff (is_staff) can change it.
    A customer with a valid token but without is_staff gets 403."""

    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS or bool(request.user and request.user.is_staff)


class CategoryViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def destroy(self, request, *args, **kwargs):
        # A category with products is protected (on_delete=PROTECT): answer 409 with a sentence, not a 500.
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "No se puede borrar una categoría que todavía tiene productos."},
                status=status.HTTP_409_CONFLICT,
            )


class ProductViewSet(viewsets.ModelViewSet):
    """CRUD of products. `?category=<id>` filters by category; JSON or multipart (to upload the image)."""

    serializer_class = ProductSerializer
    permission_classes = [IsStaffOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        # select_related: the nested category comes in the same SQL query, not one query per product.
        queryset = Product.objects.select_related("category")
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category_id=category)
        return queryset
