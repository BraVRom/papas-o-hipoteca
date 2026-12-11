# HiperDino Online 4.0.10: análisis estático

Fecha: 2026-12-10. APK proporcionada por el operador. SHA-256:
`6ca72636f497a52bc2390db73267fffc959e571e27679b2ce8e5432d02d11b0a`.

5 archivos DEX y bundle React Native `assets/index.android.bundle` (7.882.968 bytes), Hermes bytecode versión 96. Tabla decodificada: 55.957 cadenas. No se ejecutó ni se verificó la firma de la APK.

## Evidencia estática: identificadores de cadena Hermes

| ID | Cadena |
| --- | --- |
| 7914 | https://www.hiperdino.es |
| 7880 | /rest/ |
| 8049 | /rest/c9494/app/V1/config/version?apiVersion= |
| 7874 | /app/V1/catalog/categories?apiVersion= |
| 7810 | /app/V1/catalog/categories/ |
| 375 | /app/V1/catalog/product/ |
| 2650 | /app/V1/catalog/search?q= |
| 7878 | /app/V1/catalog/ean/ |
| 7886 | /app/V1/config/deliveryzone?postcode= |
| 7979 | /app/V1/shops?apiVersion= |
| 1351 | /app/V1/config/info?apiVersion= |
| 7915 | https://www.hiperdino.es/media/catalog/category/ |

Campos: price (28850), numeric_price (41527), special_price (43776), sku (53549), image_url (36361), measure_unit (38385), postcode (30255), store_code (30275), shop_code (30311), apiVersion (28235).

## Pendientes

- Confirmar mediante tráfico normal del catálogo la composición de URL, método HTTP, versión y código de tienda que corresponde a 35001. c9494 no está geolocalizado por esta evidencia.
- Verificar JSON y semántica de precios, unidades, promociones, imágenes y códigos EAN. Las cadenas por sí solas no prueban el esquema de respuesta.
- Verificar las condiciones de uso y autorización para adquisición automatizada y republicación antes de activar un recolector. No eludir bloqueos ni usar credenciales extraídas de la APK.
- Integrar posteriormente en un esquema de observaciones por cadena, fecha, zona y SKU, con equivalencia EAN revisada.

Estado: investigación estática; cero precios nuevos obtenidos, sin adaptador activo y sin catálogo publicado a partir de esta APK.

## Verificación ampliada del 10/12/2026

Se ha vuelto a comprobar el SHA-256 y el contenido ZIP de la APK. Se identificaron además:
- Hermes ID 287: `/app/V1/catalog/category/appbanner/`.
- Hermes ID 7973: `/app/V1/home?apiVersion=`.
- Hermes ID 2513: `&fw=list&apiVersion=` (parámetro presente; no implica que corresponda a una ruta concreta sin comprobar las llamadas).
- La web oficial explica que el código postal cambia la tienda suministradora, el surtido y potencialmente el precio: https://www.hiperdino.es/
- El aviso legal, secciones 4 y 6.6, restringe extracción programática y reutilización pública: https://www.hiperdino.es/c9780/aviso-legal/

La consulta de la ruta de versión no pudo verificarse desde el entorno de investigación. No se asigna c9494 al CP 35001. Para una integración autorizada, obtener confirmación del proveedor del código de tienda, apiVersion, método HTTP, esquema de catálogo y derechos de publicación. La portada ya admite un futuro archivo `data/hiperdino-catalog.json` con esquema 1, observaciones normalizadas y código postal explícito. No se crea un fichero con precios ficticios ni se reutiliza el catálogo de otra zona.

La tienda oficial y el observatorio de ofertas quedan enlazados mientras no exista un catálogo zonal confirmado.

## Captura real 11/12/2026, 03:12 UTC

El operador ejecutó GET https://www.hiperdino.es/rest/c9504/app/V1/catalog/categories?apiVersion= y recibió HTTP 200, application/json. Sin cabecera de autenticación en la petición facilitada. La respuesta incluye una cookie de sesión que no se conserva en el repositorio.

La tienda web abierta mostraba «Comprando para 35010» bajo c9504. El árbol API contiene 22 raíces, 143 nodos de segundo nivel y 701 hojas, 866 identificadores únicos. Se conserva únicamente la taxonomía pública normalizada en data/hiperdino-category-tree.json.

| ID | Categoría |
|---|---|
| 46 | Bebidas / Refrescos |
| 239 | Bebidas / Refrescos / Bebidas energéticas |
| 182 | Bebidas / Refrescos / Bebidas isotónicas |
| 451 | Frescos / Verduras y Hortalizas / Papas y Tubérculos |
| 126 | Derivados lácteos y huevos / Leches |

Siguiente comprobación: GET /rest/c9504/app/V1/catalog/categories/239?apiVersion= (ruta candidata, no validada). Determinar si contiene productos y cómo pagina. No ejecutar recorridos masivos hasta conocer el contrato, las condiciones de uso y la cobertura real. El árbol de categorías no equivale a un catálogo de precios.
