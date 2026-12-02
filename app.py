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
    """Verifica que el archivo tenga una extensión permitida."""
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

    if qr_type == "text":
        text = form.get("text", "").strip()
        if not text:
            return None, "El texto no puede estar vacío."
        return text, None

    if qr_type == "wifi":
        ssid = form.get("ssid", "").strip()
        password = form.get("password", "").strip()
        encryption = form.get("encryption", "WPA")  # WPA, WEP o nopass
        if not ssid:
            return None, "Debes ingresar el nombre de la red Wi-Fi (SSID)."
        return f"WIFI:T:{encryption};S:{ssid};P:{password};;", None

    if qr_type == "file":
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
    """Página principal con el formulario de generación de QR."""
    return render_template("index.html")


@app.route("/files/<filename>")
def serve_file(filename):
    """Sirve los archivos subidos de forma segura."""
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/api/generate", methods=["POST"])
def generate_qr():
    """Genera un código QR en PNG o SVG y lo devuelve en Base64."""
    payload, error = build_qr_payload(request.form, request.files)
    if error:
        return jsonify({"error": error}), 400

    fg_color = request.form.get("fg_color", "#000000")
    bg_color = request.form.get("bg_color", "#ffffff")
    output_format = request.form.get("format", "png").lower()

    qr = qrcode.QRCode(
        version=None,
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
        "matrix": qr.get_matrix(),
        "fg_color": fg_color,
        "bg_color": bg_color,
    })


if __name__ == "__main__":
    # host="0.0.0.0" permite probar desde el celular en la misma red Wi-Fi
    app.run(host="0.0.0.0", port=5000, debug=True)
