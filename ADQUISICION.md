# Papas o Hipoteca v0.3 — adquisición de datos

El frontend de v0.2 permanece sin cambios. Este paquete sustituye el proceso de adquisición por un descubrimiento automático de observaciones geolocalizadas y una publicación separada de equivalencias revisadas. No se fabrican precios ni se asignan catálogos a islas sin evidencia.

## Estado verificable (10-12-2026)

- Open Prices: fuente de datos abierta (ODbL), exportación Parquet oficial con unas 356.000 observaciones mundiales en la ficha consultada. No equivale a cobertura canaria. La descarga no se pudo completar desde el entorno de creación (DNS/red externa bloqueada). No se afirma que haya datos recientes en Canarias.
- `data/official-statistics.json`: diez índices oficiales de PPA de 2024 y 2025, transcritos de ISTAC; resto de España = 100. No son precios individuales. La serie insular C00011A localizada en el portal histórico termina en octubre de 2020; no es un ranking actual.
- `data/catalog-evidence.json`: tres precios publicados de sacos de papas en catálogos HiperDino distintos; fecha de observación y zona sin verificar. Cuarentena, no feed.
- `data/online-reference-sample.json`: tres observaciones fechadas con referencia CP 35001 de QuéFalta. No son precios físicos ni un promedio insular. No se ha verificado licencia de reutilización masiva y no se importan al feed.
- tuTándem: CSV de precios unitarios medianos con licencia CC BY 4.0, pero sin CP; la versión documentada consultada acaba el 3 de noviembre de 2026. Solo referencia, nunca ranking por sucursal.
- Superhub: se conoce por Awesome Canarias; no se pudo acceder al repositorio para comprobar funcionamiento/licencia. Mercadona: interfaz no oficial y robots.txt bloquea `/api` según documentación técnica de terceros; no se automatiza el acceso sin permiso. No se ha validado acceso a Carrefour, Alcampo, Lidl, Aldi ni SPAR.
- `data/feed.json` no se incluye: no existe aún un par revisado con fecha y ubicación válidas para publicar. Los precios demo anteriores se mantienen etiquetados como demo.

## Arranque en Windows o Linux (con red)

```sh
python -m pip install "pyarrow>=18,<25"
python -m unittest discover -s scripts -p 'test_*.py' -v
python scripts/discover_prices.py
python scripts/fetch_reference_data.py
```

El primer recolector descarga una sola copia de `prices.parquet` (85 MB en la ficha consultada) y extrae exclusivamente registros españoles en EUR con código postal canario, coordenadas compatibles, fecha válida y un identificador de prueba. Omite duplicados y no exporta propietarios ni fotos de recibos. Las cajas geográficas son aproximadas y conservadoras: pueden excluir observaciones cercanas a sus bordes; no reemplazan la revisión de la ubicación. Si no existen observaciones, el informe indica cero en lugar de fabricar precios. `--parquet fichero.parquet` permite probar una copia local. El informe `data/open-prices-discovery.json` incluye recuentos, cobertura en los últimos 7 días, tiendas, productos y enlaces de procedencia.

El segundo recolector descarga CSV de tuTándem y JSON-stat del ISTAC (endpoint `~latest` siguiendo la convención del catálogo; todavía no comprobado en vivo). Ambos quedan en `data/reference`, separados del feed. Valida esquemas, guarda hash y fecha de recuperación, conserva la versión previa en caso de fallo y genera `status.json`. No confundir fecha de descarga y de observación.

## Revisión inicial y publicación

1. Abrir el informe de descubrimiento y confirmar que las tiendas, códigos postales y fechas son correctos. Si la cobertura es insuficiente, pedir datos a los proveedores o recoger observaciones mediante Open Prices.
2. Para cada par, revisar el código de barras, formato real en el momento observado, tipo de producto y tienda. Registrar la ubicación y el producto en `data/sources.json` con la estructura siguiente (sustituir todos los marcadores por valores revisados; no copiar ejemplos como datos reales):

```json
{
  "locations": [],
  "pairs": []
}
```

Cada ubicación requiere `api_id` (location_id de Open Prices), `island`, `store` (una cadena de la aplicación), `name`, `lat`, `lon`. Cada par requiere `location_id`, `product` (ID de la cesta, ver FORMATS en `scripts/update_prices.py`), `barcode`, `quantity` (en g, ml, ud o lavados), `unit`, `reviewed: true`, `valid_from` (fecha ISO más antigua cuyo formato se ha comprobado). El modelo actual admite una sucursal por cadena/isla y una referencia por producto/sucursal. No asumir que una referencia de 500 g sigue teniendo 500 g en años previos. No seleccionar un producto simplemente porque coincida una palabra del nombre.
3. Ejecutar `python scripts/publish_reviewed.py`. El fichero `data/feed.json` solo se crea con observaciones aprobadas. La publicación conserva histórico por SKU/localización/fecha; si falla, no sobrescribe el feed previo. La API anterior (`scripts/update_prices.py`) sigue disponible como alternativa tras validar su contrato en vivo.
4. Publicar en GitHub si se desea. El workflow `Actualizar precios` descubre y publica una vez al día, sube el informe como artefacto y actualiza `data/feed.json` solo si existe. El workflow de referencias conserva sus resultados como artefactos independientes. Ningún workflow está ejecutado ni activado desde esta conversación. La aplicación v0.2 ya lee `data/feed.json` al alojarla vía HTTP.

## Fuentes y permisos

- Open Prices: https://huggingface.co/datasets/openfoodfacts/open-prices — ODbL, atribución a Open Food Facts. Si redistribuyes una base derivada, conserva la atribución y cumple las obligaciones de la licencia. Las imágenes de pruebas no se redistribuyen aquí.
- ISTAC PPA: https://datos.canarias.es/catalogos/estadisticas/dataset/urn-siemac-org-siemac-metamac-infomodel-statisticalresources-dataset-istac-c00011b_000001 — aviso legal ISTAC. El alcance es Canarias vs resto de España, no exclusivamente Península (puede incluir otros territorios).
- tuTándem: https://tutandem.es/datos — CC BY 4.0, datos agregados; atribución y enlace.
- QuéFalta: https://quefalta.es/metodologia/ — referencia 35001 para HiperDino; no reutilizar masivamente sin acuerdo.
- HiperDino: https://www.hiperdino.es/ — el propio sitio indica que la tienda suministradora y sus precios pueden cambiar con la dirección. No usar catálogos genéricos como precios insulares.

## Criterio de aceptación para pasar a producción

Piloto recomendado: Gran Canaria, dos o más cadenas, 10 productos básicos comparables con precios observados en la misma semana. Aumentar a 24 productos y más zonas cuando haya cobertura comprobable. Mostrar fecha, formato y ámbito (tienda/online), y excluir referencias antiguas, falta de datos o formatos no comparables. Si la fuente abierta no alcanza esa cobertura, buscar acuerdos para exportaciones CSV por CP o recogida comunitaria de tickets en Open Prices. No sustituir ausencia de datos con precios inventados.

## Pruebas y límites

Pruebas locales de código con datos sintéticos: localización geográfica, deduplicación, fechas, ausencia de prueba, normalización, publicación solo revisada, conservación ante fallo y separación de agregados. No se ha ejecutado un ciclo real de descarga y publicación. pyarrow no está instalado en este entorno; el workflow instala su dependencia. La cobertura, permisos comerciales y estabilidad de fuentes deben verificarse antes de lanzar.
