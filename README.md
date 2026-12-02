# Generador de Códigos QR con Flask

Aplicación web sencilla y **100% open source** construida con **Flask** para generar códigos QR a partir de:
- **Enlaces / URLs**
- **Archivos** (PDF, PNG, JPG, TXT): el servidor aloja el archivo y el QR apunta a su enlace de descarga/visualización.
- **Texto plano**
- **Redes Wi-Fi** (conexión automática al escanear)

Incluye personalización de colores, exportación en **PNG** o **SVG**, y una vista previa animada cuadro a cuadro (de afuera hacia adentro) antes de descargar.

---

## Requisitos

- **Python 3.10 o superior**
- Conexión a la misma red Wi-Fi (si quieres probar o escanear archivos locales desde tu celular u otros dispositivos)

---

## Cómo iniciar el proyecto en la terminal

### 1. En Windows (PowerShell)

```powershell
# Entrar a la carpeta del proyecto
cd C:\ruta\a\QR_code

# Crear entorno virtual (solo la primera vez)
python -m venv venv

# Instalar dependencias (solo la primera vez)
.\venv\Scripts\pip install -r requirements.txt

# Iniciar el servidor
.\venv\Scripts\python.exe app.py
```

### 2. En Linux / macOS

```bash
# Entrar a la carpeta del proyecto
cd /ruta/a/QR_code

# Crear entorno virtual (solo la primera vez)
python3 -m venv venv

# Activar entorno virtual e instalar dependencias (solo la primera vez)
source venv/bin/activate
pip install -r requirements.txt

# Iniciar el servidor
python app.py
```

Al iniciar verás un mensaje similar a:
```text
 * Running on all addresses (0.0.0.0)
 * Running on http://127.0.0.1:5000
 * Running on http://192.168.x.x:5000
```

---

## Cómo usarlo en local

1. Abre tu navegador en **`http://127.0.0.1:5000`**.
2. Selecciona el **Tipo de contenido** (Enlace/URL, Archivo, Texto plano o Red Wi-Fi).
3. Elige colores y formato (**PNG** o **SVG**).
4. Haz clic en **Generar Código QR**.
5. Verás la animación de construcción en la vista previa y podrás pulsar **Descargar QR**.

---

## Cómo usarlo desde otros dispositivos (celular, tablet, otra PC)

Como el servidor escucha en `0.0.0.0:5000`, cualquier dispositivo conectado a la **misma red Wi-Fi** puede entrar a la página web y escanear los QR de archivos PDF.

### Paso 1: Obtén tu IP local
- **Windows (PowerShell o CMD):**
  ```powershell
  ipconfig
  ```
  Busca `Dirección IPv4` en tu adaptador Wi-Fi o Ethernet (por ejemplo `192.168.1.45`).
- **Linux:**
  ```bash
  hostname -I
  ```
- **macOS:**
  ```bash
  ipconfig getifaddr en0
  ```

### Paso 2: Abre la web usando tu IP local
En el navegador de tu computadora o celular, entra a:
```text
http://<TU_IP_LOCAL>:5000
```
*(Ejemplo: `http://192.168.1.45:5000`)*

> **Importante para PDFs y archivos:** Si generas el QR de un PDF entrando desde `http://127.0.0.1:5000`, el QR apuntará a `127.0.0.1` y tu celular no podrá abrirlo. Si entras desde `http://<TU_IP_LOCAL>:5000`, el QR usará tu IP local y podrás escanear y abrir el PDF directamente desde cualquier teléfono en la misma red.

### Si no carga desde otro dispositivo (Firewall)
Si tu celular no logra conectar, permite el puerto `5000` en el firewall de tu sistema en red privada:
- **Windows (PowerShell como Administrador):**
  ```powershell
  New-NetFirewallRule -DisplayName "Flask QR 5000" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow
  ```
- **Linux (UFW):**
  ```bash
  sudo ufw allow 5000/tcp
  ```

---

## Cómo implementarlo en otro dispositivo o servidor

Para llevar este proyecto a otra computadora, una Raspberry Pi o un servidor en la nube:

1. **Copia los archivos del proyecto** (`app.py`, `requirements.txt` y la carpeta `templates/`) al nuevo equipo. *(No copies la carpeta `venv/` ni archivos temporales de `uploads/`).*
2. **Crea el entorno virtual e instala las dependencias** como se indicó en la sección de inicio.
3. **Ejecútalo en modo producción** (en lugar de `python app.py`):

   - **En Windows o Linux (con Waitress):**
     ```bash
     .\venv\Scripts\waitress-serve.exe --host=0.0.0.0 --port=8000 app:app
     ```
     *(En Linux: `./venv/bin/waitress-serve --host=0.0.0.0 --port=8000 app:app`)*

   - **En Linux (con Gunicorn):**
     ```bash
     pip install gunicorn
     ./venv/bin/gunicorn -w 4 -b 0.0.0.0:8000 app:app
     ```

4. *(Opcional, si lo expones a internet con dominio)* Coloca **Caddy** delante para tener HTTPS automático:
   ```text
   tudominio.com {
       reverse_proxy localhost:8000
   }
   ```

---

## Estructura del proyecto

```text
QR_code/
├── app.py              # Servidor Flask y generación de QR
├── requirements.txt    # Dependencias Python
├── templates/
│   └── index.html      # Interfaz web y animación en Canvas
├── uploads/            # Archivos subidos (creada automáticamente)
├── README.md           # Esta guía rápida de uso y despliegue
└── GUIA_QR_FLASK.md    # Documentación técnica de implementación
```
