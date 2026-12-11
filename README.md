# Papas o Hipoteca

**Proyecto independiente, no comercial y sin afiliación a supermercados.** Observatorio de precios para Canarias y herramienta de ayuda a la compra. [Web pública](https://bravrom.github.io/papas-o-hipoteca/).

## Estado actual (diciembre de 2026)

- Catálogo de Mercadona: 4.188 referencias de los almacenes 4701 (35001) y 3544 (35010), captura del 10/12/2026. Se conserva fecha, zona, SKU, formato, precio y enlace original.
- Fotografías enlazadas al servidor de Mercadona con carga diferida; no se alojan copias. Los nombres, marcas y fotografías corresponden a sus respectivos titulares.
- Actualización programada una vez al día, a las 06:21 UTC (06:21 en Canarias en invierno, 07:21 en verano). Solo el evento schedule realiza la consulta directa; los pushes y lanzamientos manuales no la repiten.
- Hasta 400 peticiones por ejecución, sin concurrencia de consultas, al menos 3 segundos entre categorías, sin credenciales, proxies, redirecciones ni reintentos. Un 401, 403, 429 o 451 pausa las consultas posteriores mediante el estado persistido; no se sortean restricciones.
- Se conserva el último catálogo válido si falla una captura. Los precios son observaciones online, no disponibilidad ni precios físicos garantizados.
- La decisión de operar el proyecto no equivale a autorización del titular para reutilizar su base de datos. No consta autorización expresa de Mercadona; sus [condiciones de uso](https://tienda.mercadona.es/legal/terms/es/) siguen siendo relevantes. No se afirma que la automatización esté aprobada por la cadena. El código abierto no concede licencias sobre contenidos de terceros.
- HiperDino: análisis técnico, sin catálogo directo confirmado.

El estado de actualización se publica en `data/mercadona-refresh-status.json`. Si se produce una restricción de acceso, no se reanuda automáticamente: corresponde revisar las condiciones y resolver la restricción por una vía legítima antes de considerar cualquier reanudación.

## Documentación histórica

Las secciones siguientes describen versiones anteriores y no sustituyen el estado actual de producción.

### v0.2

Observatorio de precios de Canarias, comparador de cestas y poder adquisitivo. Conserva el comparador, simulador de sueldo y tarjetas compartibles de v0.1.

## Ejecutar

```bash
python -m http.server 8080
```

Abre http://localhost:8080. También funciona abriendo el HTML directamente para la demo, pero la sincronización del feed necesita un servidor HTTP. Publicable en hosting estático (Netlify, GitHub Pages). No necesita Node ni compilación.

## Novedades

- Histórico por SKU, tienda, ubicación y fecha; gráfico y tabla con fuente, formato y precio normalizado.
- Señales de oferta: mínimo de los 30 días previos observados para el mismo SKU, formato y ubicación. Se indica cobertura de días y se diferencia ausencia de ahorro frente al mínimo de una referencia anunciada superior al mínimo. No constituye veredicto legal.
- Reduflación: menor cantidad y mayor precio normalizado para el mismo SKU o familia manualmente revisada. Un cambio de EAN no se vincula automáticamente.
- Ranking de las ocho islas para la cesta seleccionada, incluyendo número de tiendas completas; no representa todos los establecimientos.
- Comparativa con una referencia peninsular explícita, no media nacional ni índice IPC. Consulta del IPC oficial del ISTAC mediante enlace; el IPC del simulador sigue siendo manual.
- Mapa de sucursales con cesta completa, coordenadas explícitas y enlaces/visor OpenStreetMap bajo petición. No inventa puntos en modo demo.
- Seis recetas con coste por ración, ingredientes consumidos, desembolso por envases completos y botón para añadir a la cesta. Ordenadas por coste, no solo por promociones.
- Actualización automática diaria mediante GitHub Actions y actualización del frontend cada 15 minutos si está habilitada y abierta la web. No se ha desplegado ni activado el workflow.

## Datos: estado y límites

La demo usa datos sintéticos, incluyendo series históricas y promociones ficticias. Los nombres de cadenas son ilustrativos. No hay un feed real incluido ni se afirma que haya cobertura de ninguna tienda. Un precio importado no se verifica por el mero hecho de importar. Se excluyen del ranking precios de más de siete días, formatos diferentes del formato de referencia y datos con ubicaciones conflictivas en la misma cadena/territorio. No se mezclan demo y datos importados. Una cadena con diferentes sucursales activas queda fuera del ranking hasta seleccionar una muestra coherente; para escalar, el modelo de cesta debe evolucionar a ranking por sucursal.

El histórico conserva una observación por fecha, SKU y ubicación; la ingesta del API elige el ID de observación mayor en conflictos del mismo día, no una media ni mínimo intradiario. No se garantiza seguimiento de todos los cambios intradiarios. El almacenamiento local tiene límites; exporta el histórico antes de cerrar si el navegador avisa de fallo de guardado.

## Importación manual

CSV UTF-8 separado por `;`. La versión anterior sigue siendo compatible:

```csv
isla;tienda;producto;precio;fecha;fuente
```

La plantilla ampliada (disponible en Datos y fuentes) admite:

```csv
isla;tienda;producto;precio;fecha;fuente;sku;cantidad;unidad;precio_envase;precio_anterior_anunciado;oferta;ubicacion
```

`precio` es el importe normalizado a la unidad de referencia de la cesta. `precio_envase` es el importe pagado por el envase. `cantidad` se expresa en g, ml, ud o lavados, de acuerdo con el catálogo; `oferta` vale 0 o 1. Para precios sin metadatos de envase, deja esos campos vacíos. Los datos se validan de forma atómica; las filas incompletas o incompatibles se rechazan. Usa `Península (referencia)` en la columna isla para una muestra peninsular coherente. Consulta `README-v01.md` para los IDs del catálogo (las indicaciones sobre histórico de esa versión ya no aplican).

## Ingesta automática de datos reales (Open Prices)

El adaptador `scripts/update_prices.py` llama al API público documentado de Open Prices, con filtro por código de barras, ubicación, moneda y fecha; pagina, conserva observaciones y rechaza monedas, unidades y productos incompatibles. No extrae perfiles ni imágenes de tickets. No hay claves necesarias. **No se ha probado contra el API vivo**; las pruebas utilizan respuestas sintéticas. La configuración viene vacía para no inventar EAN, tiendas ni equivalencias. El workflow falla de forma explícita mientras no existan pares revisados, sin publicar datos falsos ni sobreescribir un feed válido.

1. Identifica una ubicación real en Open Prices y revisa su ID y coordenadas. Revisa el código de barras exacto, su cantidad, formato y equivalencia con el producto del catálogo. No uses un código postal peninsular para representar Canarias.
2. Edita `data/sources.json`. Cada `locations` lleva `api_id` (entero), `island`, `store`, `name`, `lat`, `lon`. Cada `pairs` lleva `location_id`, `product` (ID del catálogo), `barcode` (cadena de dígitos), `quantity`, `unit`, `reviewed` (true), `valid_from` (fecha desde la cual ese formato ha sido comprobado). `family_id` es opcional, solo si la equivalencia ha sido revisada. Una sucursal por cadena/territorio y un SKU por producto/sucursal en esta versión.
3. Ejecuta `python scripts/update_prices.py`. Si hay datos válidos genera `data/feed.json` atómicamente. Si no hay observaciones utilizables, conserva el fichero anterior. No confunde el precio observado con disponibilidad actual.
4. Sirve la carpeta y pulsa «Sincronizar feed publicado». En un repositorio GitHub, habilita Actions y los permisos de escritura apropiados para el flujo diario de las 06:21 UTC. Si se usa Pages, comprueba el mecanismo de publicación tras el commit automatizado; GitHub Actions puede requerir un workflow de despliegue explícito.

Ejecuta `python -m unittest discover -s scripts -p 'test_*.py'` para las pruebas del recolector. No se incluyen credenciales.

## Fuentes y licencias

- Awesome Canarias: https://github.com/GeiserX/awesome-canarias
- Open Prices: https://prices.openfoodfacts.org/api/docs y https://openfoodfacts.github.io/open-prices/guides/data/ (datos sujetos a su licencia ODbL; conserva atribución, revisa obligaciones de redistribución).
- OpenCesta: https://github.com/ruvelro/opencesta (candidato, no conectado; no se ha comprobado cobertura canaria).
- Superhub: https://github.com/eDatos/superhub (candidato, no conectado).
- ISTAC: https://www.gobiernodecanarias.org/istac/estadisticas/economiageneral/preciosconsumo/precios/E30138A.html
- OpenStreetMap: https://www.openstreetmap.org/copyright

No afiliado a las cadenas ni a las fuentes citadas. Antes de publicación pública: verificar cobertura, licencias y términos, realizar pruebas de contratos reales, validar formatos y ampliar la base de datos a almacenamiento persistente por sucursal. No usar la demo para publicar titulares sobre supermercados reales.

## Adquisición v0.3

Consulta [ADQUISICION.md](ADQUISICION.md) para el nuevo flujo, fuentes, estado y comandos.

## v0.4: publicación pública

La versión de producción inicia sin demo, intenta sincronizar el feed automáticamente y ofrece `/status/` con cobertura real, observaciones individuales, coincidencias por EAN y CP y los índices oficiales. No se asignan observaciones no revisadas a una cesta normalizada. Las comparaciones directas son entre precios observados por unidad en los últimos 7 días, no garantía de igualdad de formato, ofertas o disponibilidad. Se mantiene la atribución ODbL a Open Prices; las observaciones derivadas se redistribuyen bajo ODbL (https://opendatacommons.org/licenses/odbl/1-0/). No se redistribuyen fotos de tickets ni identificadores de usuarios.

### Desplegar desde Windows

1. Instala Git y GitHub CLI si faltan (`winget install --id Git.Git -e`, `winget install --id GitHub.cli -e`), vuelve a abrir PowerShell.
2. Extrae el ZIP en una carpeta nueva. Dentro, ejecuta `powershell -NoProfile -ExecutionPolicy Bypass -File .\Publicar.ps1`. El script autentica la cuenta BraVRom, crea el repositorio **público** `papas-o-hipoteca`, configura Pages como GitHub Actions y lanza el workflow. No guarda tokens ni sobrescribe repositorios existentes. Si GitHub solicita permisos de workflows, concede el ámbito `workflow` mediante `gh auth refresh -h github.com -s workflow` y continúa manualmente.
3. Verifica `gh run list --repo BraVRom/papas-o-hipoteca --workflow pages.yml`. URL prevista: https://bravrom.github.io/papas-o-hipoteca/ (solo después de un despliegue correcto).

El workflow se ejecuta en cada push a main, manualmente y diariamente a las 06:21 UTC. Conserva el feed aprobado y la última captura válida ante fallos; vuelve a desplegar en el mismo workflow, ya que un push realizado con GITHUB_TOKEN no dispara otro workflow. El estado muestra explícitamente los errores y la antigüedad. GitHub puede suspender cron tras inactividad o por sus límites de uso. La cobertura de supermercados no está confirmada.

Si la instalación se interrumpe tras crear el repositorio, no vuelvas a ejecutar el instalador a ciegas: revisa `git remote -v`, `git status`, `gh repo view BraVRom/papas-o-hipoteca`. Si el repositorio vacío es el que acabas de crear, ejecuta `git push -u origin main`. En Settings > Pages, elige GitHub Actions y lanza `gh workflow run pages.yml --repo BraVRom/papas-o-hipoteca --ref main`. Si falla por permisos, revisa los logs; no fuerces el push. La fuente principal sigue siendo Open Prices y los pares para la cesta requieren revisión manual. No se incluyen catálogos HiperDino/Mercadona sin permisos o zona confirmada.
