# Catálogo de SPAR Gran Canaria

El extractor usa la consulta pública `ProductList` de la tienda online. La captura de El Pilar del 11 de diciembre de 2026 completó 437 categorías y 5.140 productos únicos. Los IDs coincidieron con el listado de la tienda sin filtros. Mascotas (023) devolvió 78 productos en siete páginas durante la prueba inicial.

Desde la raíz del proyecto:

```powershell
python scripts/collect_spar.py --checkpoint .spar-checkpoint --output data/spar-gc-catalog.json
python -m http.server 8000
```

Abre http://localhost:8000 y selecciona SPAR Gran Canaria. Si se interrumpe la descarga, repite el comando con el mismo checkpoint. Usa `--store-id` y `--postcode` para otra tienda con código postal verificado. La captura describe la tienda seleccionada. La disponibilidad por dirección y el stock físico quedan por comprobar.

El permiso de republicación del catálogo está pendiente de verificar.
