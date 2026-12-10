# Piloto Mercadona 35001: ReefAPI

Estado: candidato, no conectado ni autorizado para republicación masiva.

- Documentación: https://reefapi.com/docs/mercadona
- Condiciones: https://reefapi.com/terms
- Alta gratuita: https://reefapi.com/signup
- Ejemplo documentado el 02/11/2026: CP 35001, almacén 4701, leche semidesnatada Hacendado 6 L, 5,16 EUR. Madrid 4,98 EUR. No es un precio actual verificado por este proyecto.

## Prueba privada

Crear una clave propia y revisar las condiciones antes de usarla. No activar suscripciones ni introducir claves en archivos, commits o GitHub Pages.

PowerShell:
```powershell
$secure = Read-Host "Clave ReefAPI" -AsSecureString
$env:REEF_API_KEY = [System.Net.NetworkCredential]::new("", $secure).Password
$env:REEF_PILOT_ENABLED = "1"
try { python scripts/reef_mercadona_pilot.py } finally {
  Remove-Item Env:REEF_API_KEY, Env:REEF_PILOT_ENABLED -ErrorAction SilentlyContinue
}
```

Máximo 11 solicitudes, una comprobación geográfica y diez búsquedas. Se detiene ante errores y no hace reintentos. Solo devuelve recuentos, no descarga ni publica un catálogo. El esquema exacto de la respuesta en vivo debe verificarse: el piloto falla de forma cerrada si el CP, el almacén, la marca temporal o el esquema no están confirmados.

## Antes de producción

Obtener confirmación escrita sobre publicación de precios, históricos, atribución y licencia, y derechos de terceros. Verificar respuesta real; acordar presupuesto y frecuencia; conservar la clave exclusivamente en un secreto de Actions; publicar solo campos permitidos y mantener histórico independiente de las observaciones Open Prices. No interpretar el almacén como tienda física. Una consulta correcta no equivale a permiso de redistribución.

Con el coste documentado de 1 crédito por acción, 11 solicitudes diarias consumirían hasta 330 créditos en 30 días. Los 1000 créditos iniciales no se presuponen renovables. No activar recargas automáticas.
