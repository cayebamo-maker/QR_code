# Guía para implementar un Generador de Códigos QR con Flask (100% Open Source)

Esta guía explica paso a paso cómo construir una aplicación web sencilla con **Flask** para generar códigos QR a partir de **URLs/enlaces, texto, redes Wi-Fi, contactos (vCard)** y **archivos como PDFs**.

---

## 1. ¿Cómo funciona un QR para archivos (PDF, imágenes, etc.)?

Un código QR estándar almacena texto (hasta ~2,953 bytes en modo binario), por lo que **no puede contener un archivo PDF completo dentro de los píxeles del QR**.

La forma estándar de hacerlo es:
1. El usuario sube el PDF a tu servidor Flask.
2. Flask guarda el archivo con un nombre seguro y único (por ejemplo, usando `uuid`).
3. Flask genera una **URL de descarga/visualización** (ejemplo: `https://tudominio.com/archivo/a1b2c3d4.pdf`).
4. El código QR codifica **esa URL**. Cuando alguien escanea el QR con su celular, el navegador abre o descarga el PDF automáticamente.

Para URLs, texto, Wi-Fi o vCards, los datos van **directamente** dentro del QR sin necesidad de guardar archivos en el servidor.

---

## 2. Stack Tecnológico (100% Open Source)

| Componente | Herramienta | Licencia | Propósito |
| :--- | :--- | :--- | :--- |
| **Backend Web** | [Flask](https://flask.palletsprojects.com/) | BSD-3-Clause | Servidor web, rutas, carga de archivos y API |
| **Generador de QR** | [qrcode](https://github.com/lincolnloop/python-qrcode) + [Pillow](https://python-pillow.org/) | BSD / HPND | Creación de códigos QR en formato PNG y SVG |
| **Estilos Frontend** | [Pico.css](https://picocss.com/) (opcional) o CSS puro | MIT | Interfaz limpia y responsiva sin compiladores ni Node.js |
| **Servidor Producción** | [Waitress](https://docs.pylonsproject.org/projects/waitress/) (Windows/Linux) o [Gunicorn](https://gunicorn.org/) (Linux) | ZPL / MIT | Servidor WSGI listo para producción |
| **Proxy / HTTPS** | [Caddy](https://caddyserver.com/) o [Nginx](https://nginx.org/) | Apache-2.0 / BSD | Dominio público y certificados SSL automáticos (Let's Encrypt) |

---

## 3. Estructura del Proyecto

```text
qr_generator/
├── app.py                  # Aplicación principal de Flask
├── requirements.txt        # Dependencias de Python
├── templates/
│   └── index.html          # Página web principal (formulario + vista previa)
├── static/
│   └── style.css           # Estilos opcionales personalizados
└── uploads/                # Carpeta donde se guardan los PDFs subidos
```

---

## 4. Instalación y Configuración Inicial

### Requisitos previos
- **Python 3.10+** instalado.

### Crear entorno virtual e instalar dependencias

```bash
# 1. Crear carpeta del proyecto y entrar
mkdir qr_generator
cd qr_generator

# 2. Crear entorno virtual
python -m venv venv

# 3. Activar entorno virtual
# En Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# En Linux / macOS:
source venv/bin/activate

# 4. Instalar librerías
pip install flask qrcode[pil] waitress
```

Crea el archivo `requirements.txt` con:

```text
Flask>=3.0.0
qrcode[pil]>=7.4.2
Pillow>=10.0.0
waitress>=3.0.0
```

---

## 5. Implementación del Backend (`app.py`)

El backend tendrá tres responsabilidades principales:
1. **`GET /`**: Mostrar la interfaz web (`index.html`).
2. **`POST /api/generate`**: Recibir los datos del formulario (URL, texto, Wi-Fi o un archivo PDF), generar la imagen QR en memoria y devolverla en **Base64** (o como imagen descargable) junto con el enlace generado.
3. **`GET /files/<filename>`**: Servir de forma segura los PDFs subidos para que puedan abrirse al escanear el QR.

### Código de ejemplo para `app.py`

```python
import io
import os
import uuid
import base64
from flask import Flask, render_template, request, jsonify, send_from_directory, url_for
from werkzeug.utils import secure_filename
import qrcode
from qrcode.image.svg import SvgPathImage

app = Flask(__name__)

# Configuración
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # Límite de 16 MB por archivo

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def build_qr_payload(form, files) -> tuple[str | None, str | None]:
    """
    Construye el texto que irá dentro del código QR según el tipo elegido.
    Retorna (payload, error).
    """
    qr_type = form.get("type", "url")

    if qr_type == "url":
        url = form.get("url", "").strip()
        if not url:
            return None, "Debes ingresar una URL válida."
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        return url, None

    elif qr_type == "text":
        text = form.get("text", "").strip()
        if not text:
            return None, "El texto no puede estar vacío."
        return text, None

    elif qr_type == "wifi":
        ssid = form.get("ssid", "").strip()
        password = form.get("password", "").strip()
        encryption = form.get("encryption", "WPA")  # WPA, WEP o nopass
        if not ssid:
            return None, "Debes ingresar el nombre de la red Wi-Fi (SSID)."
        return f"WIFI:T:{encryption};S:{ssid};P:{password};;", None

    elif qr_type == "file":
        if "file" not in files:
            return None, "No se seleccionó ningún archivo."
        file = files["file"]
        if file.filename == "":
            return None, "Nombre de archivo vacío."
        if not allowed_file(file.filename):
            return None, "Tipo de archivo no permitido (usa PDF, PNG, JPG o TXT)."

        # Guardar con nombre único para evitar colisiones o sobrescrituras
        ext = secure_filename(file.filename).rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], unique_name))

        # Generar URL pública/local hacia el archivo
        file_url = url_for("serve_file", filename=unique_name, _external=True)
        return file_url, None

    return None, "Tipo de QR no soportado."


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/files/<filename>")
def serve_file(filename):
    """Sirve los archivos subidos de forma segura."""
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/api/generate", methods=["POST"])
def generate_qr():
    payload, error = build_qr_payload(request.form, request.files)
    if error:
        return jsonify({"error": error}), 400

    fg_color = request.form.get("fg_color", "#000000")
    bg_color = request.form.get("bg_color", "#ffffff")
    output_format = request.form.get("format", "png").lower()

    qr = qrcode.QRCode(
        version=None,  # Ajuste automático de tamaño
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    buffer = io.BytesIO()

    if output_format == "svg":
        img = qr.make_image(image_factory=SvgPathImage)
        img.save(buffer)
        mime_type = "image/svg+xml"
    else:
        img = qr.make_image(fill_color=fg_color, back_color=bg_color)
        img.save(buffer, format="PNG")
        mime_type = "image/png"

    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")

    return jsonify({
        "payload": payload,
        "mime_type": mime_type,
        "image_base64": f"data:{mime_type};base64,{encoded}",
        "format": output_format,
    })


if __name__ == "__main__":
    # host="0.0.0.0" permite probar desde tu celular en la misma red Wi-Fi
    app.run(host="0.0.0.0", port=5000, debug=True)
```

> **Nota sobre pruebas en red local:** Si ejecutas con `host="0.0.0.0"` y accedes desde tu computadora usando `http://<TU_IP_LOCAL>:5000` (en lugar de `localhost`), el `url_for(..., _external=True)` usará tu IP local automáticamente. Así, cuando escanees el QR de un PDF con tu teléfono conectado al mismo Wi-Fi, ¡podrás abrir el PDF directamente en el celular!

---

## 6. Implementación del Frontend (`templates/index.html`)

Usaremos HTML limpio + **Pico.css** (open source, licencia MIT) y JavaScript nativo (`fetch` + `FormData`) para que el usuario cambie de pestaña (URL, Texto, Wi-Fi, Archivo/PDF), genere el QR al instante y pueda descargarlo.

```html
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Generador de Códigos QR</title>
  <!-- Pico.css: Framework CSS minimalista Open Source (MIT) -->
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css" />
  <style>
    .grid-layout {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 2rem;
      align-items: start;
    }
    @media (max-width: 768px) {
      .grid-layout { grid-template-columns: 1fr; }
    }
    .qr-preview {
      text-align: center;
      padding: 1.5rem;
      border: 1px dashed var(--pico-muted-border-color);
      border-radius: 8px;
    }
    .qr-preview img {
      max-width: 260px;
      width: 100%;
      margin-bottom: 1rem;
    }
    .hidden { display: none; }
  </style>
</head>
<body>
  <main class="container">
    <header>
      <h1>Generador de Códigos QR</h1>
      <p>Crea códigos QR para enlaces, texto, redes Wi-Fi o archivos PDF.</p>
    </header>

    <div class="grid-layout">
      <!-- Formulario -->
      <article>
        <form id="qr-form">
          <label for="qr-type">Tipo de contenido</label>
          <select id="qr-type" name="type">
            <option value="url">Enlace / URL</option>
            <option value="file">Archivo (PDF, Imagen, TXT)</option>
            <option value="text">Texto plano</option>
            <option value="wifi">Red Wi-Fi</option>
          </select>

          <!-- Campo URL -->
          <div id="field-url" class="type-field">
            <label for="url">URL o liga</label>
            <input type="text" id="url" name="url" placeholder="https://ejemplo.com" />
          </div>

          <!-- Campo Archivo -->
          <div id="field-file" class="type-field hidden">
            <label for="file">Sube tu PDF o documento (máx. 16 MB)</label>
            <input type="file" id="file" name="file" accept=".pdf,.png,.jpg,.jpeg,.txt" />
          </div>

          <!-- Campo Texto -->
          <div id="field-text" class="type-field hidden">
            <label for="text">Texto</label>
            <textarea id="text" name="text" rows="3" placeholder="Escribe cualquier texto..."></textarea>
          </div>

          <!-- Campo Wi-Fi -->
          <div id="field-wifi" class="type-field hidden">
            <label for="ssid">Nombre de la red (SSID)</label>
            <input type="text" id="ssid" name="ssid" placeholder="MiRedWiFi" />
            <label for="password">Contraseña</label>
            <input type="password" id="password" name="password" placeholder="Contraseña" />
            <label for="encryption">Seguridad</label>
            <select id="encryption" name="encryption">
              <option value="WPA">WPA/WPA2</option>
              <option value="WEP">WEP</option>
              <option value="nopass">Sin contraseña</option>
            </select>
          </div>

          <!-- Opciones visuales -->
          <div class="grid">
            <div>
              <label for="fg_color">Color QR</label>
              <input type="color" id="fg_color" name="fg_color" value="#000000" />
            </div>
            <div>
              <label for="bg_color">Fondo</label>
              <input type="color" id="bg_color" name="bg_color" value="#ffffff" />
            </div>
            <div>
              <label for="format">Formato</label>
              <select id="format" name="format">
                <option value="png">PNG</option>
                <option value="svg">SVG (Vector)</option>
              </select>
            </div>
          </div>

          <button type="submit" id="submit-btn">Generar Código QR</button>
          <p id="error-msg" style="color: #d32f2f;"></p>
        </form>
      </article>

      <!-- Resultado -->
      <article class="qr-preview">
        <h3>Vista previa</h3>
        <div id="result-container" class="hidden">
          <img id="qr-image" src="" alt="Código QR generado" />
          <p><small id="qr-payload-text" style="word-break: break-all;"></small></p>
          <a id="download-btn" href="#" download="codigo-qr.png" role="button" class="secondary">
            Descargar QR
          </a>
        </div>
        <p id="placeholder-text">Completa el formulario y presiona "Generar Código QR".</p>
      </article>
    </div>
  </main>

  <script>
    const typeSelect = document.getElementById("qr-type");
    const fields = document.querySelectorAll(".type-field");
    const form = document.getElementById("qr-form");
    const errorMsg = document.getElementById("error-msg");
    const resultContainer = document.getElementById("result-container");
    const placeholderText = document.getElementById("placeholder-text");
    const qrImage = document.getElementById("qr-image");
    const downloadBtn = document.getElementById("download-btn");
    const payloadText = document.getElementById("qr-payload-text");

    // Cambiar campos visibles según el tipo seleccionado
    typeSelect.addEventListener("change", () => {
      fields.forEach(f => f.classList.add("hidden"));
      document.getElementById(`field-${typeSelect.value}`).classList.remove("hidden");
      errorMsg.textContent = "";
    });

    // Enviar formulario vía Fetch
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errorMsg.textContent = "";

      const formData = new FormData(form);
      const response = await fetch("/api/generate", {
        method: "POST",
        body: formData
      });

      const data = await response.json();

      if (!response.ok) {
        errorMsg.textContent = data.error || "Ocurrió un error al generar el QR.";
        return;
      }

      qrImage.src = data.image_base64;
      downloadBtn.href = data.image_base64;
      downloadBtn.download = `codigo-qr.${data.format}`;
      payloadText.textContent = `Contenido: ${data.payload}`;

      placeholderText.classList.add("hidden");
      resultContainer.classList.remove("hidden");
    });
  </script>
</body>
</html>
```

---

## 7. Cómo ejecutar en desarrollo

```bash
python app.py
```

Abre en tu navegador:
- `http://127.0.0.1:5000` (solo en tu PC).
- `http://<TU_IP_LOCAL>:5000` (para probar escaneando con tu celular en el mismo Wi-Fi).

---

## 8. Consideraciones de Seguridad y Mantenimiento

Si vas a exponer esta aplicación en internet, ten en cuenta:

1. **Límite de tamaño**: `MAX_CONTENT_LENGTH` evita que alguien llene tu disco subiendo archivos enormes.
2. **Validación de archivos**: Además de la extensión, puedes usar `python-magic` (o verificar los *magic bytes* `%PDF-`) para confirmar que el archivo subido es realmente un PDF.
3. **Limpieza automática**: Crea una tarea programada (cron en Linux o Programador de Tareas en Windows) para borrar archivos de `uploads/` que tengan más de X días, evitando que el disco se llene.
4. **No usar el servidor de desarrollo en producción**: En producción usa **Waitress** o **Gunicorn**.

---

## 9. Despliegue en Producción (Open Source)

### Opción A: Waitress (funciona en Windows y Linux)

```bash
waitress-serve --host=0.0.0.0 --port=8000 app:app
```

### Opción B: Gunicorn (Linux)

```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### Proxy inverso con HTTPS automático (Caddy)

Si tienes un dominio apuntando a tu servidor Linux, con **Caddy** obtienes HTTPS gratuito (Let's Encrypt) con un archivo `Caddyfile` de 3 líneas:

```text
tu-dominio.com {
    reverse_proxy localhost:8000
}
```

---

## 10. Ideas de Mejoras Futuras

- **Más tipos de QR**: vCard (tarjetas de contacto), ubicación geográfica (`geo:lat,lon`), enlaces directos a WhatsApp (`https://wa.me/521...`), o correos (`mailto:`).
- **Base de datos ligera**: Usar **SQLite** (incluido en Python) para llevar un historial de QRs generados, asignar fechas de expiración a los PDFs o contar cuántas veces se escanea un enlace (QR dinámicos).
- **Logo en el centro del QR**: Usar `Pillow` junto con `ERROR_CORRECT_H` (30% de corrección de errores) para incrustar un logotipo en el centro del código QR sin perder legibilidad.
