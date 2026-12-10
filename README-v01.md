# Papas o Hipoteca 🥔

Comparador de cestas y poder adquisitivo de Canarias. MVP independiente, sin backend, sin registro y sin dependencias externas.

## Ejecutar

Abre `index.html` en un navegador moderno o sirve la carpeta con `python -m http.server 8080` y entra en `http://localhost:8080`. Para Netlify o GitHub Pages, publica la carpeta que contiene `index.html`. No se necesita compilación.

## Funciones

- Ocho islas, seis cadenas configuradas, 24 formatos comparables; la disponibilidad de demostración es ficticia.
- Cestas personalizadas y tres plantillas; búsqueda y filtros.
- Ranking exclusivamente de cestas completas. No se convierte la ausencia de datos en precio cero.
- Optimización exacta para una o dos tiendas, con coste de visita adicional.
- Sueldo real: `actual / (anterior * (1 + inflación acumulada)) - 1`. Horas de trabajo: coste / (sueldo neto / horas mensuales).
- Presupuesto mensual estimado; tarjeta compartible PNG y texto, sin salario explícito.
- Importación CSV atómica, validación de filas, exportación y almacenamiento local (sujeto a disponibilidad del navegador).

## Datos

La aplicación arranca con precios sintéticos, **no precios reales ni disponibilidad verificada**. Al importar observaciones se sustituye la demo, nunca se mezclan. El sistema conserva la observación más reciente por isla, cadena y producto. No conserva histórico de precios. Un precio importado no se verifica contra su fuente. No se seleccionan automáticamente las observaciones por antigüedad; antes de publicar, implementar una política de caducidad.

CSV UTF-8 con separador punto y coma:

```csv
isla;tienda;producto;precio;fecha;fuente
```

Usa los nombres de isla y tienda de la aplicación, identificadores del catálogo y fecha ISO 8601 (AAAA-MM-DD). El precio debe corresponder al formato indicado, ser positivo y tener hasta dos decimales. Introduce una fuente rastreable (URL o identificador de ticket). No uses datos personales de tickets. No se admiten campos vacíos.

### Identificadores y formatos

| ID | Formato |
|---|---|
| papas | 1 kg |
| platano | 1 kg |
| tomate | 1 kg |
| cebolla | 1 kg |
| manzana | 1 kg |
| zanahoria | 1 kg |
| pollo | 1 kg |
| huevos | 12 M |
| atun | 240 g escurridos |
| lentejas | 1 kg |
| arroz | 1 kg |
| pasta | 500 g |
| gofio | 1 kg |
| aceite | 1 L |
| pan | 500 g |
| sal | 1 kg |
| leche | 1 L |
| yogur | 4 × 125 g |
| queso | 250 g |
| cafe | 250 g |
| agua | 5 L |
| papel | 12 rollos |
| detergente | 30 lavados |
| fregaplatos | 750 mL |

## Roadmap antes de publicar como comparador real

1. Comprobar licencias, condiciones de acceso, disponibilidad territorial y cobertura de Superhub y OpenCesta. No realizar scraping sin evaluar permisos, carga y condiciones de uso.
2. Ingesta con adaptadores, cache, reintentos y controles de calidad. Usar región o código postal, formato, EAN si existe, fechas, promoción, impuestos, disponibilidad y fuente. No inferir cobertura de una tienda por cadena.
3. Histórico inmutable y reglas de caducidad. Comparar únicamente equivalentes con cantidades reales de compra; distinguir precio normalizado y desembolso real.
4. Consultar IPC oficial del ISTAC con periodo, serie y metodología identificados. No confundir índice de compra de vivienda, alquiler y coste de vida.
5. Añadir aportación de tickets anonimizados, moderación, detección de duplicados, historial de cambios, alertas y PWA. No exponer datos personales ni claves en el frontend.
6. Pruebas de contratos de fuentes, seguridad, accesibilidad y rendimiento en dispositivos reales.

## Referencias

- https://github.com/GeiserX/awesome-canarias
- https://github.com/eDatos/superhub
- https://github.com/ruvelro/opencesta
- https://www3.gobiernodecanarias.org/aplicaciones/operacionesistac/operations/E30138A

No se han integrado estos servicios todavía. Este proyecto no está afiliado a las cadenas ni al ISTAC.
