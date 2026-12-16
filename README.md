<div align="center">

<img src="assets/logo.svg" width="116" alt="Logotipo de Papas o Hipoteca">

# Papas o Hipoteca

### Compara precios de la compra en Canarias, con fecha y zona a la vista.

**Una herramienta independiente para buscar productos, comparar precios observados y preparar la cesta.**

[**Abrir la web**](https://bravrom.github.io/papas-o-hipoteca/) · [Ver fuentes y cobertura](https://bravrom.github.io/papas-o-hipoteca/status/) · [Consultar la hoja de ruta](docs/RETAILER-ROADMAP.md)

</div>

---

## El problema

Comparar la compra a mano lleva tiempo. El mismo producto puede aparecer con nombres, formatos y categorías distintos según el supermercado. Además, un precio sin fecha ni zona puede inducir a error.

**Papas o Hipoteca** reúne observaciones de catálogos consultables para Gran Canaria y Tenerife. Ayuda a encontrar referencias, revisar las diferencias y guardar una lista sencilla desde el móvil.

> La aplicación informa de precios observados. No garantiza existencias, precio en tienda física ni disponibilidad para una dirección concreta.

## Qué queremos conseguir

- Que cualquier persona pueda buscar un producto sin conocer la categoría exacta que usa cada tienda.
- Mostrar el precio junto a la tienda, la zona y la fecha de observación.
- Facilitar comparaciones sin confundir tamaños, cantidades o variedades.
- Ayudar a detectar dónde sale más barato un artículo y cuánto podría ahorrar el usuario.
- Hacer que la búsqueda y la cesta sean cómodas también en móviles y con letra ampliada.
- Añadir cobertura de otras cadenas cuando exista una fuente verificable y adecuada.

## Así se usa

La ilustración muestra el recorrido principal de la web. Es un esquema explicativo, no una captura literal de la interfaz.

<p align="center">
  <img src="docs/flujo-de-compra.svg" width="920" alt="Esquema de búsqueda, consulta de precios por tienda y zona, y preparación de la cesta">
</p>

1. **Busca** por nombre, marca o formato. La búsqueda admite variantes comunes de escritura.
2. **Compara** las referencias disponibles. Comprueba el tamaño, la tienda, la fecha y el código postal.
3. **Guarda** lo que te interesa en la cesta y prepara tu lista de compra.

## Funciones

- Buscador con normalización de tildes, espacios, algunas erratas y unidades equivalentes.
- Categorías simplificadas para recorrer el catálogo.
- Comparación por código de barras cuando está disponible y coincidencias aproximadas claramente señaladas.
- Precio por unidad o medida cuando los datos permiten calcularlo.
- Filtros por cadena y categoría, orden por precio y fotos de producto cuando la fuente las ofrece.
- Cesta persistente en el navegador, con controles para preparar la lista.
- Interfaz adaptable a móvil, teclado, zoom y letra ampliada.
- Indicadores de fecha, zona y fuente para contextualizar cada observación.

## Cobertura y límites

| Zona | Catálogos presentes en el proyecto | Qué significa |
|---|---|---|
| Gran Canaria | Mercadona, HiperDino y SPAR Gran Canaria | Hay datos de catálogo publicados con zona y fecha asociadas. La cobertura puede variar entre cadenas. |
| Tenerife | Mercadona, zona postal 38001 | La cobertura disponible se limita a esa captura y no representa toda la isla. |

Las cadenas adicionales como Carrefour, Lidl, Aldi, Unide, Tu Trébol y Alteza siguen en investigación. Tener una tienda en Canarias o publicar un folleto no significa que exista una API pública, precios por sucursal o permiso para reutilizar sus datos.

Antes de interpretar una comparación:

- Comprueba que coinciden variedad, formato y cantidad.
- Una coincidencia aproximada puede ser un producto parecido. La interfaz la etiqueta para que se revise.
- Los catálogos representan observaciones online, no inventario físico.
- Los precios pueden cambiar. Mira siempre la fecha indicada.
- Los gastos de envío no están incluidos.
- La cobertura postal no equivale a cobertura de todas las tiendas de la isla.

## Objetivos del proyecto

### Prioridad actual

1. Mejorar la búsqueda y la clasificación de productos.
2. Hacer que la experiencia móvil sea fácil para personas con distintos niveles de soltura digital.
3. Evitar comparaciones entre formatos que no sean equivalentes.
4. Mantener fecha, tienda, zona y fuente unidos a cada precio.
5. Investigar nuevas fuentes con criterios de cobertura, trazabilidad y permisos.

### Criterios para incorporar una cadena

Una fuente nueva debe aportar datos que se puedan identificar y mantener. Como mínimo, hay que conocer de dónde sale el precio, cuándo se observó y a qué tienda o zona corresponde. Si esa información no está verificada, no se presenta como una comparación local confirmada.

## Privacidad y uso responsable

- El proyecto no está afiliado a Mercadona, HiperDino, SPAR ni a otras cadenas.
- Los nombres, marcas y fotografías pertenecen a sus titulares.
- Las imágenes se cargan desde las fuentes que las ofrecen. El proyecto no declara ser propietario de ellas.
- La automatización de catálogos y la publicación de contenidos de terceros pueden estar sujetas a condiciones de uso y permisos. El código abierto del proyecto no concede esos permisos.
- No se sortean bloqueos, autenticación, CAPTCHA ni límites técnicos.
- Consulta el estado y las fuentes de datos en la [página de transparencia](https://bravrom.github.io/papas-o-hipoteca/status/).

## Ejecutar en local

No requiere compilación. Desde la carpeta del proyecto:

```bash
python -m http.server 8080
```

Abre [http://localhost:8080](http://localhost:8080).

La aplicación se sirve como web estática. Algunas funciones que dependen de datos remotos pueden no funcionar si se abre el HTML directamente desde el disco.

## Estructura del proyecto

```text
.
├── index.html                 # Buscador, comparación y cesta
├── advanced.html              # Herramientas adicionales
├── status/index.html          # Fuentes y cobertura publicada
├── data/                      # Catálogos y metadatos de publicación
├── scripts/                   # Captura, validación e importación
├── docs/                      # Diseño técnico y hoja de ruta
└── assets/                    # Recursos visuales del proyecto
```

## Documentación

- [Hoja de ruta de supermercados](docs/RETAILER-ROADMAP.md)
- [API y análisis de HiperDino](docs/HIPERDINO-API.md)
- [Fuente de SPAR Gran Canaria](docs/SPAR-GC-API.md)
- [Fuentes de referencia y datos abiertos](docs/REEFAPI.md)

## Contribuir

Se agradecen mejoras en accesibilidad, búsqueda, visualización y documentación. Para proponer una fuente de precios, incluye la URL original, fecha de consulta, isla o tienda a la que corresponde y cualquier condición de uso conocida.

Si vas a abrir una propuesta, explica el problema que resuelve y cómo verificaste el comportamiento. No incluyas credenciales, cookies, datos personales ni capturas de tráfico con información de sesión.

## Licencia y atribución

Consulta la licencia y los avisos de cada fuente antes de reutilizar datos o recursos. Los datos abiertos pueden tener condiciones de atribución o redistribución propias. Las marcas, fotografías y catálogos de terceros no pasan a ser propiedad del proyecto.

---

<div align="center">

**Menos vueltas para comparar. Más claridad para decidir.**

[Web pública](https://bravrom.github.io/papas-o-hipoteca/) · [Fuentes y cobertura](https://bravrom.github.io/papas-o-hipoteca/status/)

</div>

## Diseño del catálogo
La portada adopta una identidad de supermercado de proximidad con los colores del logotipo original, pasillos visuales generados a partir de las categorías y referencias disponibles en el catálogo seleccionado, y acceso directo a la cesta. No se simulan ofertas, stock ni precios. Los filtros y datos de origen se conservan; los iconos SVG de las categorías son locales, sin dependencias externas.
