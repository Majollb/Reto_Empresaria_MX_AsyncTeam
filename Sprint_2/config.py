import os
import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# Directorio raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent

# Configuración de base de datos
DATABASE_URL = os.environ.get("DATABASE_URL")
DATABASE_PATH = BASE_DIR / "database" / "tickets.db"

# Directorio de subida de archivos adjuntos (HU-05)
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

# Límite máximo de tamaño de archivo: 10 MB exactos (HU-05)
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB = 10,485,760 bytes
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'txt', 'docx', 'xlsx', 'zip'}

# Clave secreta para firma criptográfica de sesiones (HMAC)
SECRET_KEY = os.environ.get("APP_SECRET_KEY", "bajio_security_secret_key_2026_super_secure")

# Nombre de la cookie de sesión
SESSION_COOKIE_NAME = "bajio_session"

# Duración de la sesión en segundos (8 horas)
SESSION_MAX_AGE = 8 * 3600

# Puerto del servidor web
SERVER_PORT = int(os.environ.get("PORT", 5000))
SERVER_HOST = os.environ.get("HOST", "127.0.0.1")

# Datos corporativos y zona horaria oficial de México
COMPANY_NAME = "AUTOMATIZACIÓN Y SOFTWARE DEL BAJÍO"
SYSTEM_NAME = "Sistema de Tickets de Mantenimiento"
TIMEZONE_NAME = os.environ.get("APP_TIMEZONE", "America/Mexico_City")
TIMEZONE_LABEL = "Hora Ciudad de México (America/Mexico_City)"


def now_mx() -> datetime.datetime:
    """Retorna la fecha/hora actual en zona horaria de México (sin tzinfo para consistencia SQL/ISO)."""
    try:
        tz = ZoneInfo(TIMEZONE_NAME)
    except Exception:
        tz = datetime.timezone(datetime.timedelta(hours=-6))
    return datetime.datetime.now(tz).replace(tzinfo=None)


def now_mx_str() -> str:
    """Retorna la fecha/hora actual de México formateada '%Y-%m-%d %H:%M:%S'."""
    return now_mx().strftime("%Y-%m-%d %H:%M:%S")


def today_mx() -> datetime.date:
    """Retorna la fecha calendario actual en zona horaria de México."""
    return now_mx().date()
