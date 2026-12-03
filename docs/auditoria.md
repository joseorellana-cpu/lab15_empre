# Auditoría de seguridad de la tienda (Laboratorio 15)

Lista de comprobación aplicada a la tienda de las semanas 13 a 15. Cada fila dice qué se revisó, qué se encontró,
qué se corrigió y qué queda pendiente. Evidencias en `docs/evidencia/` y `docs/capturas/`.

| # | Comprobación | Hallazgo | Corrección | Estado |
|---|---|---|---|---|
| 1 | Autenticación de la API | La S14 usaba el token de DRF, sin caducidad. | JWT con simplejwt: acceso de 15 min y refresco de 1 día (`JWT_ACCESS_SECONDS`, `JWT_REFRESH_SECONDS`), cabecera `Authorization: Bearer`. | Corregido |
| 2 | Permiso por defecto | La API era abierta por defecto (`AllowAny`). | `IsAuthenticated` por defecto; cada vista pública lo declara (catálogo, ingreso, refresco). | Corregido |
| 3 | Permisos por recurso | El catálogo ya era de solo lectura para clientes. | Comprobado desde fuera: catálogo sin token 200; crear producto sin token 401, con token de cliente 403, con personal 201; pedidos sin token 401. | Correcto |
| 4 | Total del pedido | Se envió un total de 0,01 y precios de 0,01 desde un cliente REST y desde el navegador. | No hizo falta corregir: la API ignoró esos campos y guardó 90,00 y 45,00 con los precios de la base de datos. Se documentó en el serializador y hay una prueba. | Correcto |
| 5 | Acceso a pedidos ajenos | Con el token de cliente1 se pidió el pedido de cliente2. | No hizo falta corregir: la API respondió 404 porque filtra por dueño (`user=request.user`). Hay una prueba. | Correcto |
| 6 | Clave secreta | `settings.py` tenía una clave por defecto escrita en el código y la clave local era corta (W009). | Sin `DJANGO_SECRET_KEY` y con `DEBUG=false` el servidor no arranca; la clave local se renovó (80 caracteres, solo en `.env`). | Corregido |
| 7 | Configuración que cambia entre máquinas | Orígenes de CORS, hosts, depuración y dirección de la API. | Todo sale de `server/.env` y `client/.env`; `.env.example` dice qué completar. En React solo va `VITE_API_URL`: el paquete del navegador no contiene ninguna clave. | Correcto |
| 8 | Claves dentro del repositorio | Búsqueda en el código y en el historial. | Ningún `.env` versionado; solo marcadores en `.env.example`. | Correcto |
| 9 | Fuerza bruta en el ingreso | Se podían probar contraseñas sin límite. | Límite de intentos por IP en `/api/auth/token/` (`LOGIN_RATE=20/minute`): el intento 21 recibe 429. | Corregido |
| 10 | Despliegue (`check --deploy`) | En producción faltaban HSTS, redirección a HTTPS y cookies seguras. | Activados cuando `DEBUG=false`. Solo queda el aviso W021 (HSTS preload). | Pendiente: decidir HSTS preload con el dominio real |
| 11 | Token en el navegador | Los tokens se guardan en `localStorage` (solo `apiClient` los toca y no se imprimen en consola). Un XSS podría leerlos. | Mitigado: acceso de vida corta y React escapa el texto. | Pendiente: llevar el refresco a una cookie `HttpOnly` |
| 12 | Cierre de sesión | Con JWT, «Salir» borra los tokens en el cliente, pero el refresco sigue siendo válido hasta que vence. | — | Pendiente: lista negra de tokens (`token_blacklist`) |
| 13 | Errores con detalles internos | Con `DEBUG=true` Django muestra trazas. | En producción `DEBUG=false` (comprobado con `check --deploy`). | Correcto |
| 14 | Dependencias | Versiones fijadas en `requirements.txt` y `package-lock.json`. | — | Pendiente: revisar avisos con `pip-audit` y `npm audit` antes de desplegar |
