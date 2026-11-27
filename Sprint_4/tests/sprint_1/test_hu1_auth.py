import os
import sys
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

site_candidates = [
    Path.home() / "AppData" / "Roaming" / "Python" / "Python313" / "site-packages",
    Path(os.environ.get("APPDATA", "")) / "Python" / "Python313" / "site-packages",
    Path(os.environ.get("APPDATA", "")) / "Python" / f"Python{sys.version_info.major}{sys.version_info.minor}" / "site-packages",
    Path(r"C:\Program Files\Unity\Hub\Editor\6000.6.3f1\Editor\Data\PlaybackEngines\WebGLSupport\BuildTools\Emscripten\python\Lib\site-packages")
]
for p in site_candidates:
    if p.is_dir() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

from app import app
from database.db import init_db

def test_historia_usuario_1():
    print("\n" + "="*70)
    print(" INICIANDO PRUEBAS DE HISTORIA DE USUARIO 1 (FLASK): AUTENTICACIÓN")
    print("="*70)

    init_db(force_reset=True)
    app.config["TESTING"] = True
    client = app.test_client()

    # Criterio 1: Activo con credenciales válidas inicia sesión
    print("[TEST 1.1] Intento de login con cuenta activa y credenciales válidas (admin@sistema.mx)...")
    res = client.post("/login", data={"identificador": "admin@sistema.mx", "password": "Admin123"}, follow_redirects=False)
    assert res.status_code == 302, f"Esperado 302 Found, obtenido: {res.status_code}"
    assert "/dashboard" in res.headers.get("Location", "")
    print(" -> PASÓ: Usuario activo inicia sesión en Flask y es redirigido al dashboard.")

    # Criterio 2: Credenciales inválidas no revelan cuál dato falló
    client.get("/logout")
    print("[TEST 1.2] Login con contraseña incorrecta...")
    res_bad_pwd = client.post("/login", data={"identificador": "admin@sistema.mx", "password": "ClaveIncorrecta"})
    assert res_bad_pwd.status_code == 401
    html_pwd = res_bad_pwd.data.decode("utf-8")
    assert "Acceso denegado. Las credenciales ingresadas no son válidas o la cuenta no se encuentra activa." in html_pwd

    client.get("/logout")
    print("[TEST 1.3] Login con usuario inexistente...")
    res_bad_user = client.post("/login", data={"identificador": "noexiste@sistema.mx", "password": "Admin123"})
    assert res_bad_user.status_code == 401
    html_user = res_bad_user.data.decode("utf-8")
    assert "Acceso denegado. Las credenciales ingresadas no son válidas o la cuenta no se encuentra activa." in html_user
    print(" -> PASÓ: Mensaje de error genérico uniforme en ambos casos sin revelar datos.")

    # Criterio 3: Cuenta inactiva no entra
    from models.user import UserModel
    UserModel.create_user("inactivo", "inactivo@sistema.mx", "Inactivo123", "Inactivo Test", "Usuario", "Inactivo")
    client.get("/logout")
    print("[TEST 1.4] Login con cuenta inactiva (inactivo@sistema.mx)...")
    res_inactive = client.post("/login", data={"identificador": "inactivo@sistema.mx", "password": "Inactivo123"})
    assert res_inactive.status_code == 401
    html_inact = res_inactive.data.decode("utf-8")
    assert "Acceso denegado. Las credenciales ingresadas no son válidas o la cuenta no se encuentra activa." in html_inact
    print(" -> PASÓ: Cuenta inactiva es rechazada con el mismo mensaje genérico uniforme.")

    # Criterio 4: Cierre de sesión elimina acceso protegido
    print("[TEST 1.5] Verificando acceso protegido con sesión activa...")
    client.post("/login", data={"identificador": "admin@sistema.mx", "password": "Admin123"})
    res_dash = client.get("/dashboard")
    assert res_dash.status_code == 200

    print("[TEST 1.6] Ejecutando cierre de sesión (/logout)...")
    res_logout = client.get("/logout", follow_redirects=False)
    assert res_logout.status_code == 302
    assert "notice=logged_out" in res_logout.headers.get("Location", "")

    print("[TEST 1.7] Verificando que la sesión cerrada ya NO permite acceso a páginas protegidas...")
    res_dash_blocked = client.get("/dashboard", follow_redirects=False)
    assert res_dash_blocked.status_code == 302
    assert "/login" in res_dash_blocked.headers.get("Location", "")

    res_login_page = client.get("/login?notice=logged_out")
    assert "Tu sesión ha finalizado correctamente." in res_login_page.data.decode("utf-8")
    print(" -> PASÓ: Cierre de sesión revoca inmediatamente el acceso y muestra banner verde de confirmación.")

    # Criterio 5: Registro público deshabilitado (solo Admin puede crear usuarios)
    print("[TEST 1.8] Verificando que el login NO ofrece auto-registro ni enlace a /register...")
    client.get("/logout")
    res_no_existe = client.post("/login", data={"identificador": "nuevo_operador@bajio.mx", "password": "Operador123"})
    assert res_no_existe.status_code == 401
    html_ne = res_no_existe.data.decode("utf-8")
    assert "Acceso denegado. Las credenciales ingresadas no son válidas o la cuenta no se encuentra activa." in html_ne
    assert "¿El usuario no existe? Créalo ahora mismo" not in html_ne
    assert "Crear Usuario y Acceder" not in html_ne
    assert "/register" not in html_ne
    assert "/recuperar-password" not in html_ne
    assert "Comunícate con el administrador del sistema." in html_ne
    print(" -> PASÓ: Pantalla de login no ofrece auto-registro ni recuperación de contraseña.")

    print("[TEST 1.9] Verificando que /register (GET y POST) está bloqueado para el público...")
    res_reg_get = client.get("/register")
    assert res_reg_get.status_code == 403
    res_reg_post = client.post("/register", data={
        "identificador": "nuevo_operador@bajio.mx",
        "password": "Operador123",
        "nombre_completo": "Juan Operador Nuevo"
    }, follow_redirects=False)
    assert res_reg_post.status_code == 403
    assert UserModel.get_by_identifier("nuevo_operador@bajio.mx") is None, "No debe crearse usuario vía /register"
    print(" -> PASÓ: Ruta /register bloqueada con 403; solo Admin puede crear usuarios.")

    # Criterio 6: Creación exclusiva por Admin y validación estricta de correo (@) y contraseña robusta
    print("[TEST 1.10] Verificando que solo el Admin puede crear usuarios con validaciones estrictas...")
    client.post("/login", data={"identificador": "admin@sistema.mx", "password": "Admin123"})
    res_admin_ok = client.post("/admin/usuarios", data={
        "username": "nuevo_operador",
        "email": "nuevo_operador@bajio.mx",
        "password": "Operador123",
        "nombre_completo": "Juan Operador Nuevo",
        "rol": "Usuario",
        "estado": "Activo"
    }, follow_redirects=False)
    assert res_admin_ok.status_code == 302
    u_created = UserModel.get_by_identifier("nuevo_operador@bajio.mx")
    assert u_created is not None and u_created["rol"] == "Usuario"

    # Validaciones de correo y contraseña desde /admin/usuarios
    res_no_at = client.post("/admin/usuarios", data={
        "username": "sinarroba",
        "email": "correosinat.com",
        "password": "Password123",
        "nombre_completo": "Test Sin Arroba",
        "rol": "Usuario",
        "estado": "Activo"
    })
    assert res_no_at.status_code == 400
    assert "correo electrónico" in res_no_at.data.decode("utf-8")

    res_short = client.post("/admin/usuarios", data={
        "username": "shortpwd",
        "email": "user_short@bajio.mx",
        "password": "P1a",
        "nombre_completo": "Test Corta",
        "rol": "Usuario",
        "estado": "Activo"
    })
    assert res_short.status_code == 400
    assert "8 caracteres" in res_short.data.decode("utf-8")

    res_no_upper = client.post("/admin/usuarios", data={
        "username": "noupper",
        "email": "user_noupper@bajio.mx",
        "password": "password123",
        "nombre_completo": "Test Sin Mayus",
        "rol": "Usuario",
        "estado": "Activo"
    })
    assert res_no_upper.status_code == 400
    assert "mayúscula" in res_no_upper.data.decode("utf-8")

    # Verificar que un usuario normal NO puede crear usuarios
    client.get("/logout")
    client.post("/login", data={"identificador": "nuevo_operador@bajio.mx", "password": "Operador123"})
    res_non_admin = client.post("/admin/usuarios", data={
        "username": "intruso",
        "email": "intruso@bajio.mx",
        "password": "Password123",
        "nombre_completo": "Intruso",
        "rol": "Usuario",
        "estado": "Activo"
    })
    assert res_non_admin.status_code == 403
    assert UserModel.get_by_identifier("intruso@bajio.mx") is None
    print(" -> PASÓ: Solo Admin crea usuarios y se validan estrictamente correo y contraseña.")

    # Criterio 7: Recuperación de contraseña pública deshabilitada (/recuperar-password)
    print("[TEST 1.11] Verificando que /recuperar-password (GET y POST) está bloqueado...")
    client.get("/logout")
    res_recup_get = client.get("/recuperar-password")
    assert res_recup_get.status_code == 403

    res_recup = client.post("/recuperar-password", data={
        "identificador": "nuevo_operador@bajio.mx",
        "nueva_contrasena": "NuevaClave456",
        "confirm_password": "NuevaClave456"
    }, follow_redirects=False)
    assert res_recup.status_code == 403

    # La contraseña anterior sigue intacta
    res_login_nueva = client.post("/login", data={
        "identificador": "nuevo_operador@bajio.mx",
        "password": "NuevaClave456"
    }, follow_redirects=False)
    assert res_login_nueva.status_code == 401
    print(" -> PASÓ: Ruta /recuperar-password bloqueada con 403 y contraseña sin cambios.")

    # Criterio 8: Replay de cookie previa al /logout falla (sesión revocada en servidor)
    print("[TEST 1.12] Verificando que el replay de cookie previa a /logout falla...")
    client_replay_src = app.test_client()
    res_login_src = client_replay_src.post(
        "/login",
        data={"identificador": "admin@sistema.mx", "password": "Admin123"},
        follow_redirects=False
    )
    assert res_login_src.status_code == 302
    assert client_replay_src.get("/dashboard").status_code == 200
    pre_logout_cookie = client_replay_src.get_cookie("session")
    assert pre_logout_cookie is not None, "Debe existir cookie de sesión tras login"

    res_out = client_replay_src.get("/logout", follow_redirects=False)
    assert res_out.status_code == 302

    replay_client = app.test_client()
    replay_client.set_cookie("session", pre_logout_cookie.value)
    res_replay = replay_client.get("/dashboard", follow_redirects=False)
    assert res_replay.status_code == 302, f"Replay post-logout debe redirigir (302), obtenido {res_replay.status_code}"
    assert "/login" in res_replay.headers.get("Location", "")
    print(" -> PASÓ: Sesión revocada en servidor impide replay de cookie previa al logout.")

    # Criterio 9: Protección CSRF estricta cuando ENFORCE_CSRF_IN_TESTS=True
    print("[TEST 1.13] Verificando protección CSRF en POST /login (403 sin token, éxito con token)...")
    import re
    try:
        app.config["ENFORCE_CSRF_IN_TESTS"] = True
        csrf_client = app.test_client()
        get_login = csrf_client.get("/login")
        assert get_login.status_code == 200
        login_html = get_login.data.decode("utf-8")
        m = re.search(r'name="csrf_token"\s+value="([^"]+)"', login_html)
        assert m, "El formulario de login debe incluir input hidden csrf_token"
        csrf_val = m.group(1)

        res_no_csrf = csrf_client.post(
            "/login",
            data={"identificador": "admin@sistema.mx", "password": "Admin123"},
            follow_redirects=False
        )
        assert res_no_csrf.status_code == 403, f"POST /login sin CSRF debe retornar 403, obtenido {res_no_csrf.status_code}"

        res_with_csrf = csrf_client.post(
            "/login",
            data={"identificador": "admin@sistema.mx", "password": "Admin123", "csrf_token": csrf_val},
            follow_redirects=False
        )
        assert res_with_csrf.status_code == 302, f"POST /login con CSRF válido debe retornar 302, obtenido {res_with_csrf.status_code}"
        assert "/dashboard" in res_with_csrf.headers.get("Location", "")
        print(" -> PASÓ: CSRF bloquea POST sin token con 403 y permite POST con token válido.")
    finally:
        app.config["ENFORCE_CSRF_IN_TESTS"] = False

    print("="*70)
    print(" TODOS LOS CRITERIOS DE HISTORIA DE USUARIO 1 (FLASK) VERIFICADOS EXITOSAMENTE!")
    print("="*70 + "\n")

if __name__ == "__main__":
    test_historia_usuario_1()

