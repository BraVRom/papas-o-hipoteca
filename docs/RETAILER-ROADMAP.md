# Integración de supermercados (Gran Canaria)

Orden: HiperDino → SPAR Gran Canaria → Lidl → Aldi. Fecha de revisión: 2026-12-11.

## HiperDino

- Análisis APK y rutas candidatas: [HIPERDINO-API.md](HIPERDINO-API.md).
- Web oficial: https://www.hiperdino.es/
- Ejemplo de categoría pública paginada: https://www.hiperdino.es/c9504/bebidas/refrescos.html . La copia consultada tiene una antigüedad de cuatro meses; no se ha verificado su código postal. No usar sus precios como actuales.
- La página oficial advierte que el CP cambia surtido y precio. No se asignará c9494 ni c9504 a 35001/35010 sin evidencia.
- Consultas de versión y deliveryzone desde el entorno de investigación no accesibles. No se ha observado un contrato JSON vivo ni un código HTTP de bloqueo.
- Aviso legal (https://www.hiperdino.es/c9780/aviso-legal/), apartado 6, restringe extracción programática y reproducción. No se presupone permiso ni se automatizan consultas hasta resolver las condiciones.
- Fuente secundaria candidata: https://tutandem.es/datos ofrece CSV CC BY 4.0 de precios unitarios agregados. El adaptador de referencia existente no los confunde con precios locales por producto; falta zona específica.
- Otro comparador, https://lasupercesta.es/supermercado/hiperdino, declara 8396 referencias el 10/12/2026. Esto no verifica su licencia para el catálogo ni la zona de cada referencia.

### Diagnóstico de una sesión normal (sin acceso a cuentas)

1. Abrir la web oficial en una ventana privada sin iniciar sesión. Abrir DevTools (F12), pestaña Network y recargar.
2. Elegir CP 35010 o 35001 por la interfaz, abrir Bebidas → Refrescos y una ficha pública, pasar a otra página si la interfaz lo permite. No introducir datos personales ni comprar.
3. Exportar HAR **sanitizado**, no incluir datos sensibles. Mantener el HAR local.
4. En la copia local actualizada del proyecto:

```powershell
python scripts/inspect_retailer_har.py "$env:USERPROFILE\Downloads\hiperdino.har" --retailer hiperdino --out "$env:USERPROFILE\Downloads\hiperdino-diagnostico.json"
```

Revisar el diagnóstico antes de compartirlo. El script no realiza solicitudes de red ni reproduce sesiones. Filtra rutas conocidas, GET, host, parámetros y campos de catálogo; por diseño puede omitir endpoints no reconocidos. No envía cookies, cabeceras, cuerpo completo ni datos de cuenta. Si no detecta JSON, revisar en DevTools la respuesta pública que contiene los productos y suministrar únicamente una muestra sin datos personales. No compartir HAR completo ni credenciales.

## SPAR Gran Canaria

- Catálogo público: https://www.spargrancanariaonline.es/products
- Categoría: https://www.spargrancanariaonline.es/products/bebidas/006
- 24 categorías principales visibles en la página, nombre, precio, precio unitario, precio anterior e imágenes alojadas en image.api.tisaone.net. La copia consultada de Bebidas no es reciente ni demuestra la zona.
- Condiciones: https://www.spargrancanariaonline.es/terms-and-conditions
- La ayuda indica que los precios online corresponden a la tienda física seleccionada, con excepciones promocionales: https://www.spargrancanariaonline.es/customer-service
- El inspector admite `--retailer spar-gc`; aún no se ha confirmado un endpoint de catálogo JSON ni identificador de tienda. Los 24 grupos no equivalen a 24 peticiones de un API.

## Lidl

- Directorio de tiendas regional: https://www.lidl.es/s/es-ES/tiendas/canarias/
- Folletos de alimentación vigentes; no confundir tienda online de bazar con catálogo alimentario por establecimiento.
- Proyecto candidato para revisar: https://github.com/jgalea/grocery-cli declara adaptador lidl-es, pero falta comprobar su vigencia, precios y zona Canaria. No se ha instalado ni ejecutado.
- Usar únicamente ofertas con edición regional confirmada y fechas de validez.

## Aldi

- La web oficial https://www.aldi.es/ confirma que no dispone de tienda online en España.
- Tienda local: https://www.aldi.es/encuentra-tu-supermercado/las-palmas-de-gran-canaria/carretera-general-del-norte-157/3604693.html
- Folletos: https://www.aldi.es/folleto.html . La cadena avisa de variaciones regionales.
- Proyecto candidato grocery-cli declara GROCERY_ALDI_REGION para Canarias; verificar si sigue funcionando y qué cobertura tiene antes de utilizarlo.

## Contrato de integración

Los archivos data/hiperdino-catalog.json, data/spar-gc-catalog.json, data/lidl-catalog.json y data/aldi-catalog.json son opcionales. No existen precios ficticios para estas cadenas. El frontend acepta esquema 1, fecha real de captura, SKU, nombre, categoría, precio, fuente HTTPS, código postal y zona. Lidl y Aldi se habilitan como observaciones de folleto con region_verified=true, channel=flyer y valid_from/valid_until; un precio fuera de vigencia no entra en cesta. HiperDino y SPAR usarán channel=online y zona confirmada. La disponibilidad no se deduce de la presencia en catálogo. Imágenes originales únicamente, con carga diferida y dominio comprobado. No hay automatización de nuevos proveedores aún.

Pendiente: confirmación de los contratos reales de datos, normalización por cadena, pruebas con capturas reales, condiciones de reutilización y publicación. No utilizar precios antiguos sin fecha conocida como observaciones recientes.
