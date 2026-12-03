# Detección de Fraude Bancario

Interfaz académica conectada a una API FastAPI para simular compras con tarjetas de crédito y visualizar alertas reales de fraude. La aplicación utiliza PHP, HTML, CSS y JavaScript sin frameworks ni dependencias externas.

## Ejecutar en XAMPP

1. Conserva el proyecto dentro de la carpeta `htdocs` de XAMPP. En este entorno está en `D:\Archivos de programas\xampp\htdocs\fraude-bancario`.
2. Inicia FastAPI desde `fase2/apiFraude`:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn main:app --reload
   ```

3. Inicia Apache desde el panel de control de XAMPP.
4. Abre `http://localhost/fraude-bancario/` en el navegador.

FastAPI debe estar disponible en `http://127.0.0.1:8000`. PHP utiliza cURL a través de `api/proxy.php`; el navegador no llama directamente a FastAPI.

## Estructura

- `index.php`: estructura HTML del panel.
- `api/config.php`: URL base única de FastAPI.
- `api/proxy.php`: intermediario PHP con acciones permitidas y cURL.
- `assets/css/estilos.css`: estilos responsive de la interfaz.
- `assets/js/app.js`: carga real de clientes, tarjetas, comercios y POS; simulación y filtros de alertas.

## Alcance de la demostración

Los datos se consultan desde FastAPI y SQL Server. El simulador permite editar las 39 variables que recibe el modelo; las variables históricas y derivadas se envían como anulaciones manuales de los valores calculados por la API. La decisión, el riesgo y el bloqueo de tarjetas se toman exclusivamente en FastAPI. Cada simulación se registra en la base de datos y un rechazo puede bloquear la tarjeta seleccionada.
