# Guía de diseño y revisión de Papas o Hipoteca

La interfaz es un comparador canario de precios: la búsqueda, los datos de producto y la lista de compra tienen prioridad sobre la decoración. El aspecto debe responder a su propósito y público, no a una plantilla de IA.

## Identidad y composición
- Mantener la marca azul marino y amarilla y el logotipo. Usar color para indicar acciones, selección o estados reales; no inventar diferencias mediante franjas.
- Evitar degradados que reduzcan contraste, neón distractor, fondos de puntos/cuadrículas, halos, glassmorphism y sombras decorativas. No sustituirlos automáticamente por otra estética de moda (crema, serif, terracota, etc.).
- Evitar hero gigante, dos CTA por defecto, pastillas redundantes, bento genérico, tres tarjetas iguales para prioridades distintas, tarjetas anidadas, simetría/centrado forzados y espacio vacío sin función.
- Separar grupos con alineación, espacio y divisores. Reservar bordes y redondeado para comunicar la función. Personalizar librerías de componentes; no utilizar su apariencia de fábrica como identidad.
- Sistema de espaciado y paleta coherentes, densidad ajustada a la tarea.

## Tipografía y contenido
- Tipografía legible con identidad propia; no Inter/Geist por inercia. Monoespaciada para datos que lo requieran. Evitar mayúsculas largas, cursivas sin énfasis real, etiquetas diminutas, títulos siempre gruesos y cifras gigantes sin contexto.
- Español natural y específico. Evitar marketing intercambiable, anglicismos innecesarios, guiones largos repetidos, antítesis prefabricadas, iconos ambiguos, emojis decorativos, flechas repetidas y numeración que sugiera un orden inexistente.
- Botones con verbos concretos. Los precios deben indicar formato, tienda, zona, fecha y fuente cuando proceda. No presentar estimaciones ni posibles coincidencias como datos confirmados.
- Sin testimonios, capturas, estadísticas, actividad, estados «popular» o funcionalidades ficticias. Explicitar límites, ausencia de datos y su procedencia.

## Interacción y accesibilidad
- Acceso inmediato al catálogo; ayuda opcional. Evitar modales triviales, fundidos repetitivos y procesos ficticios.
- Estados de carga, error y vacío específicos; ofrecer recuperación. Acciones destructivas con confirmación o deshacer.
- Etiquetas accesibles, foco visible, teclado y táctil; evitar interacción exclusiva al pasar el ratón. Comprobar contraste, zoom, letra grande, modo sencillo y reducción de movimiento.
- Preservar el estado útil de filtros; evitar cambios de posición, barras que tapen contenido y pérdida de foco al actualizar listas.
- Mantener los controles operativos; deshabilitarlos y explicar la causa cuando no estén disponibles. No inventar funcionalidades.

## Checklist antes de publicar
- [ ] Probar búsqueda por nombre y código, filtros, orden, cambio de isla y estados sin resultados.
- [ ] Probar comparación exacta y posible, cesta, cantidad, marcado, vaciado, copia y compartir.
- [ ] Probar carga parcial, error de red, fotos ausentes y datos caducados.
- [ ] Verificar 320, 375, 768, 1024 y 1440 px, zoom al 200 %, teclado, foco, contraste y lector de pantalla.
- [ ] Verificar que la primera visita no se bloquea por tutoriales, y que modo sencillo/letra grande siguen disponibles.
- [ ] Revisar capturas reales de móvil y escritorio. Usar Playwright y axe-core cuando exista un entorno de pruebas; no dar por superadas pruebas que no se han ejecutado.
- [ ] Confirmar que no se han alterado las reglas de equivalencia, fuentes, cobertura territorial ni cálculos salvo cambio explícito y probado.

Estos criterios son heurísticas de calidad, no una prueba de autoría. Un patrón se admite si aporta una ventaja de uso, semántica o de marca verificable.
