# SPAR Gran Canaria: investigación de catálogo
Fecha: 2026-12-11.

- Tienda pública: https://www.spargrancanariaonline.es/products
- Categoría: https://www.spargrancanariaonline.es/products/bebidas/006
- 24 familias principales visibles en la web. El comunicado de lanzamiento del 18/10/2024 anunciaba más de 25.000 referencias; no es una medición actual ni por tienda.
- Los listados muestran precio, unidad de medida, precio anterior cuando existe, peso aproximado y fotografías de image.api.tisaone.net.
- Fuente corporativa: https://spargrancanaria.es/spar-gran-canaria-lanza-su-propia-plataforma-de-venta-online/
- Las condiciones de uso (https://www.spargrancanariaonline.es/terms-and-conditions, apartados 3 y 40-54 en la copia consultada) contemplan registro y restricciones de reproducción y transmisión. No consta autorización expresa. No sortear requisitos de acceso.
- Las páginas indexadas disponibles no prueban precios actuales ni tienda seleccionada. No se publicarán como observaciones locales.
- No se ha identificado todavía el endpoint de productos, el esquema de respuesta, la paginación ni el identificador de tienda. No se deduce el host de API de productos del host de imágenes.
- El acceso al navegador conectado no está disponible en esta sesión; el entorno de ejecución tampoco resuelve DNS del sitio.

## Siguiente diagnóstico

Abrir la tienda normal sin iniciar sesión, si permite ver el catálogo. En DevTools > Network > Fetch/XHR, recargar y navegar por Bebidas, Frutas y verduras u otra categoría. Identificar la petición que contiene los productos y su precio. Facilitar solo método, host y ruta pública, parámetros de categoría/paginación/tienda no sensibles, código HTTP y una muestra JSON de productos sin datos de cuenta. No enviar cookies, Authorization, tokens, HAR completo ni datos personales. Si no existen peticiones JSON, comprobar si el HTML de documento incluye los productos. Si exige autenticación, no intentar saltarla.

El inspector offline existente scripts/inspect_retailer_har.py permite analizar un HAR sanitizado localmente con --retailer spar-gc, pero su lista de rutas es provisional. La ausencia de coincidencias no demuestra que no exista una API.

## Criterios de implementación

Una consulta diaria, no reintentar restricciones, conservar último catálogo válido, deduplicar SKU oficiales, distinguir precio por kg de precio por unidad y precio aproximado. No usar descuentos exclusivos de una cuenta como precios generales. Fotografías enlazadas al origen cuando se verifique el patrón y se resuelvan las condiciones de reutilización. Priorizar todas las familias, no solamente bebidas. Ningún recolector SPAR activo por ahora.
