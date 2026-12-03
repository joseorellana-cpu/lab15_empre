# Laboratorio 15 – Seguridad en una aplicación de comercio electrónico

Proyecto acumulativo del curso **Desarrollo de Aplicaciones Empresariales** (Tecsup, 4-C24-A). Parte de la tienda de la
semana 13 (catálogo con categorías y productos) y le añade **pedidos**, **ingreso con token**, **carrito** compartido y
la pantalla **mis pedidos**.

## Novedades de la semana 15 (seguridad)

| Pieza | Dónde vive | Qué hace |
|---|---|---|
| JWT | `server/config/settings.py`, `server/accounts/` | `POST /api/auth/token/` → `{access, refresh, user}`; `POST /api/auth/token/refresh/` → `{access}`. Cabecera `Authorization: Bearer <access>`. Vida configurable (`JWT_ACCESS_SECONDS`, `JWT_REFRESH_SECONDS`). |
| Permisos | `settings.py`, `catalog/views.py`, `orders/views.py` | `IsAuthenticated` por defecto; catálogo público para leer y solo `is_staff` para escribir; pedidos con token y solo los propios. |
| Token en el cliente | `client/src/services/apiClient.js` | Único lugar que guarda los tokens; el interceptor añade `Bearer`, refresca ante un 401 y, si no puede, cierra la sesión y lleva al ingreso. |
| Secretos | `server/.env`, `client/.env` | `DJANGO_SECRET_KEY` obligatoria con `DEBUG=false`; en React solo `VITE_API_URL`. |
| Fuerza bruta | `accounts/views.py` | `LOGIN_RATE` intentos de ingreso por minuto (429 al pasarse). |
| Auditoría | `docs/auditoria.md` | Hallazgos, correcciones y pendientes. |

## Novedades de la semana 14

| Pieza | Dónde vive | Qué hace |
|---|---|---|
| `Order` y `OrderItem` | `server/orders/models.py`, `admin.py` | Pedido con usuario, fecha, estado y total; cada línea guarda el precio del momento. En el admin, las líneas van dentro del pedido. |
| Ingreso | `server/accounts/` | `POST /api/auth/login/` valida con Django y devuelve `{token, user}` (TokenAuthentication). También `GET /api/auth/me/` y `POST /api/auth/logout/`. |
| Pedidos | `server/orders/views.py`, `serializers.py` | `IsAuthenticated`; el servidor calcula el total con sus precios y descuenta el stock en una transacción. `GET /api/orders/` devuelve solo los pedidos del usuario. |
| Sesión | `client/src/context/AuthContext.jsx` | Identidad y token en el estado y en `localStorage`; el token va en `Authorization: Token <key>`. |
| Carrito | `client/src/context/CartContext.jsx` | Estado compartido en la raíz (agregar, cambiar cantidad, quitar), contador en la cabecera y persistencia en `localStorage`. |
| Rutas | `client/src/App.jsx` | Catálogo, detalle, carrito, ingreso y mis pedidos (protegida con `RequireAuth`). |

El catálogo se lee sin ingresar; crear, editar o borrar productos exige un usuario del personal (`is_staff`).

## Reparto entre servidor y cliente

| Pieza | Dónde vive | Qué hace |
|---|---|---|
| Modelos `Category` y `Product` | `server/catalog/models.py` | Los datos y sus reglas (precio ≥ 0, existencias ≥ 0, una categoría por producto, no se borra una categoría con productos). |
| Administrador | `server/catalog/admin.py` | Alta y mantenimiento del catálogo con listados, filtros, búsqueda y miniatura de la imagen. |
| Serializadores | `server/catalog/serializers.py` | El producto **anida su categoría** al leer (una sola petición trae lo que pinta la tarjeta); al escribir recibe `category_id`. |
| ViewSets y router | `server/catalog/views.py`, `urls.py` | `/api/categories/` y `/api/products/` (CRUD) con filtro `?category=<id>`; `select_related` evita una consulta por producto. |
| Cliente de Axios | `client/src/services/apiClient.js` | La **única** instancia de Axios y la dirección base (`VITE_API_URL`). |
| Servicios | `client/src/services/productService.js`, `categoryService.js` | Listar, obtener uno, crear, modificar y eliminar. Ningún componente llama a Axios. |
| Páginas | `client/src/pages/CatalogPage`, `ProductFormPage` | Catálogo (tres estados, filtro por categoría, borrar) y alta/edición con el mismo formulario. |
| Componentes | `client/src/components/ProductCard`, `CategoryFilter`, `ErrorBoundary` | Piezas de interfaz sin acceso a la red. |

El servidor decide **qué es válido** (los mensajes de validación vienen de la API); el cliente decide **cómo se ve** y
nunca escribe una dirección a mano.

## Estructura

```
lab13_empre/
├── server/                      # Django + DRF
│   ├── config/                  # settings.py (CORS, MEDIA), urls.py
│   ├── catalog/                 # app del catálogo (S13)
│   │   ├── management/commands/seed_catalog.py
│   │   ├── models.py  serializers.py  views.py  urls.py  admin.py  tests.py
│   └── productos/               # recurso de la semana 12 (se conserva)
├── client/                      # React + Vite
│   └── src/
│       ├── services/            # apiClient.js, productService.js, categoryService.js
│       ├── pages/               # CatalogPage/, ProductFormPage/
│       ├── components/          # ProductCard/, CategoryFilter/, ErrorBoundary/
│       └── utils/getErrorMessage.js
└── docs/                        # entregable, capturas y evidencias
```

## Cómo levantarlo

### Servidor (Django)
```bash
cd server
python -m venv .venv
.\.venv\Scripts\activate        # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # y completa los valores
python manage.py migrate
python manage.py seed_catalog   # 3 categorías y 9 productos con imagen
python manage.py createsuperuser   # y crea desde /admin/ dos usuarios de prueba
python manage.py runserver 8000
```
API en `http://127.0.0.1:8000/api/`, administrador en `http://127.0.0.1:8000/admin/`. Las imágenes subidas se guardan en
`server/media/` (no se versiona; `seed_catalog` las vuelve a generar).

### Cliente (React)
```bash
cd client
npm install
cp .env.example .env            # VITE_API_URL=http://127.0.0.1:8000/api
npm run dev
```
Cliente en `http://localhost:5173/`. CORS solo admite ese origen (`CORS_ALLOWED_ORIGINS` en `server/.env`).

## API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/categories/` | Categorías (para el filtro y el formulario) |
| POST | `/api/categories/` | Crear categoría |
| GET/PATCH/PUT/DELETE | `/api/categories/{id}/` | Detalle, modificar, borrar (409 si tiene productos) |
| GET | `/api/products/` | Productos con la categoría anidada |
| GET | `/api/products/?category={id}` | Productos de una categoría |
| POST | `/api/products/` | Crear producto (JSON o multipart con imagen) |
| GET/PATCH/PUT/DELETE | `/api/products/{id}/` | Detalle, modificar, borrar |
| POST | `/api/auth/token/` | Ingreso: `{username, password}` → `{access, refresh, user}` |
| POST | `/api/auth/token/refresh/` | `{refresh}` → `{access}` |
| GET | `/api/auth/me/` | Identidad del token (401 sin token) |
| GET | `/api/orders/` | Mis pedidos (requiere token) |
| POST | `/api/orders/` | Crear pedido `{items:[{product_id, quantity}]}` (requiere token) |
| GET | `/api/health/` | Comprobación de vida |

## Verificación
```bash
cd server && python manage.py test             # 24 pruebas: catálogo, JWT, permisos y pedidos
cd client && npm run build
```

## Observaciones
- No hay credenciales en el código: todo sale de `.env` (ver `.env.example`).
- La categoría elegida en el catálogo vive en la dirección (`/?categoria=<id>`), así que sobrevive a recargar la página.
- Tras crear, editar o borrar, el catálogo refleja el cambio sin recargar la página (navegación de React y estado local).
