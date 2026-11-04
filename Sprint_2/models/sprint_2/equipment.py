import datetime
import re
from config import now_mx, now_mx_str, today_mx
from database.db import get_db_connection

class AreaModel:
    @staticmethod
    def get_all(active_only: bool = False):
        conn = get_db_connection()
        query = "SELECT * FROM areas"
        params = []
        if active_only:
            query += " WHERE estado = 'Activo'"
        query += " ORDER BY nombre ASC;"
        rows = conn.execute(query, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(area_id: int):
        conn = get_db_connection()
        row = conn.execute("SELECT * FROM areas WHERE id = ?;", (area_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_area(codigo: str, nombre: str, descripcion: str = "", estado: str = "Activo"):
        if not codigo or not codigo.strip():
            return None, "El código del área es obligatorio."
        if not nombre or not nombre.strip():
            return None, "El nombre del área es obligatorio."

        clean_codigo = codigo.strip().upper()
        clean_nombre = nombre.strip()

        conn = get_db_connection()
        # Verificar unicidad
        existing = conn.execute("SELECT id FROM areas WHERE lower(codigo) = lower(?) OR lower(nombre) = lower(?);", (clean_codigo, clean_nombre)).fetchone()
        if existing:
            conn.close()
            return None, "Ya existe un área con el mismo código o nombre."

        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO areas (codigo, nombre, descripcion, estado, created_at)
            VALUES (?, ?, ?, ?, ?);
        """, (clean_codigo, clean_nombre, (descripcion or "").strip(), estado, now_mx_str()))
        conn.commit()
        area_id = cursor.lastrowid
        conn.close()
        return AreaModel.get_by_id(area_id), None

    @staticmethod
    def update_area(area_id: int, codigo: str, nombre: str, descripcion: str, estado: str):
        if not codigo or not codigo.strip():
            return None, "El código del área es obligatorio."
        if not nombre or not nombre.strip():
            return None, "El nombre del área es obligatorio."

        clean_codigo = codigo.strip().upper()
        clean_nombre = nombre.strip()

        conn = get_db_connection()
        current = conn.execute("SELECT id FROM areas WHERE id = ?;", (area_id,)).fetchone()
        if not current:
            conn.close()
            return None, "Área no encontrada."
        clean_estado = estado if estado in ("Activo", "Inactivo") else "Activo"
        existing = conn.execute(
            "SELECT id FROM areas WHERE (lower(codigo) = lower(?) OR lower(nombre) = lower(?)) AND id != ?;",
            (clean_codigo, clean_nombre, area_id)
        ).fetchone()
        if existing:
            conn.close()
            return None, "Ya existe otra área con el mismo código o nombre."

        conn.execute("""
            UPDATE areas
            SET codigo = ?, nombre = ?, descripcion = ?, estado = ?
            WHERE id = ?;
        """, (clean_codigo, clean_nombre, (descripcion or "").strip(), clean_estado, area_id))
        conn.commit()
        conn.close()
        return AreaModel.get_by_id(area_id), None

    @staticmethod
    def toggle_status(area_id: int):
        conn = get_db_connection()
        row = conn.execute("SELECT estado FROM areas WHERE id = ?;", (area_id,)).fetchone()
        if not row:
            conn.close()
            return None, "Área no encontrada."
        nuevo_estado = "Inactivo" if row["estado"] == "Activo" else "Activo"
        conn.execute("UPDATE areas SET estado = ? WHERE id = ?;", (nuevo_estado, area_id))
        conn.commit()
        conn.close()
        return AreaModel.get_by_id(area_id), None


class EquipmentModel:
    @staticmethod
    def calculate_maintenance_info(fecha_ultimo_str: str, periodicidad_dias: int) -> dict:
        """Calcula el estado del mantenimiento preventivo (HU-04)."""
        if not fecha_ultimo_str or not periodicidad_dias:
            return {
                "proximo": "No programado",
                "dias_restantes": None,
                "status_badge": "badge-neutral",
                "status_texto": "Sin programar"
            }
        try:
            ultimo = datetime.datetime.strptime(str(fecha_ultimo_str)[:10], "%Y-%m-%d").date()
            proximo = ultimo + datetime.timedelta(days=int(periodicidad_dias))
            hoy = today_mx()
            delta = (proximo - hoy).days

            if delta < 0:
                return {
                    "proximo": proximo.strftime("%Y-%m-%d"),
                    "dias_restantes": delta,
                    "status_badge": "badge-danger",
                    "status_texto": f"Vencido ({abs(delta)} días)"
                }
            elif delta <= 7:
                return {
                    "proximo": proximo.strftime("%Y-%m-%d"),
                    "dias_restantes": delta,
                    "status_badge": "badge-warning",
                    "status_texto": f"Próximo ({delta} días)"
                }
            else:
                return {
                    "proximo": proximo.strftime("%Y-%m-%d"),
                    "dias_restantes": delta,
                    "status_badge": "badge-success",
                    "status_texto": f"Al día ({delta} días)"
                }
        except Exception:
            return {
                "proximo": "Fecha inválida",
                "dias_restantes": None,
                "status_badge": "badge-neutral",
                "status_texto": "Desconocido"
            }

    @staticmethod
    def get_by_id(equipment_id: int):
        conn = get_db_connection()
        query = """
            SELECT e.*, a.nombre AS area_nombre, a.codigo AS area_codigo
            FROM equipos e
            JOIN areas a ON e.area_id = a.id
            WHERE e.id = ?;
        """
        row = conn.execute(query, (equipment_id,)).fetchone()
        conn.close()
        if not row:
            return None
        res = dict(row)
        res["mantenimiento_info"] = EquipmentModel.calculate_maintenance_info(
            res.get("fecha_ultimo_mantenimiento"), res.get("periodicidad_dias")
        )
        return res

    @staticmethod
    def get_by_codigo(codigo: str):
        if not codigo:
            return None
        conn = get_db_connection()
        query = """
            SELECT e.*, a.nombre AS area_nombre, a.codigo AS area_codigo
            FROM equipos e
            JOIN areas a ON e.area_id = a.id
            WHERE lower(e.codigo) = lower(?);
        """
        row = conn.execute(query, (codigo.strip(),)).fetchone()
        conn.close()
        if not row:
            return None
        res = dict(row)
        res["mantenimiento_info"] = EquipmentModel.calculate_maintenance_info(
            res.get("fecha_ultimo_mantenimiento"), res.get("periodicidad_dias")
        )
        return res

    @staticmethod
    def get_active():
        """Retorna únicamente los equipos activos para selección en solicitudes de tickets (HU-05)."""
        return EquipmentModel.get_all(active_only=True)

    @staticmethod
    def get_all(active_only: bool = False, search: str = None, area_id: int = None, estado: str = None):
        """Lista equipos con filtros opcionales de búsqueda, área y estado (HU-04)."""
        conn = get_db_connection()
        query = """
            SELECT e.*, a.nombre AS area_nombre, a.codigo AS area_codigo,
                   (SELECT COUNT(*) FROM tickets t WHERE t.equipo_id = e.id) AS total_tickets
            FROM equipos e
            JOIN areas a ON e.area_id = a.id
            WHERE 1=1
        """
        params = []
        if active_only:
            query += " AND e.estado = 'Activo'"

        if search:
            query += " AND (LOWER(e.codigo) LIKE LOWER(?) OR LOWER(e.nombre) LIKE LOWER(?) OR LOWER(e.marca) LIKE LOWER(?) OR LOWER(e.modelo) LIKE LOWER(?) OR LOWER(e.numero_serie) LIKE LOWER(?))"
            term = f"%{search.strip()}%"
            params.extend([term, term, term, term, term])

        if area_id:
            try:
                area_val = int(area_id)
                query += " AND e.area_id = ?"
                params.append(area_val)
            except (ValueError, TypeError):
                pass

        if estado and estado in ('Activo', 'Inactivo', 'En Mantenimiento', 'Fuera de Servicio'):
            query += " AND e.estado = ?"
            params.append(estado)

        query += " ORDER BY e.estado ASC, e.codigo ASC;"
        rows = conn.execute(query, params).fetchall()
        conn.close()

        result = []
        for r in rows:
            d = dict(r)
            d["mantenimiento_info"] = EquipmentModel.calculate_maintenance_info(
                d.get("fecha_ultimo_mantenimiento"), d.get("periodicidad_dias")
            )
            result.append(d)
        return result

    @staticmethod
    def create_equipment(
        codigo: str,
        nombre: str,
        marca: str,
        modelo: str,
        numero_serie: str,
        area_id: int,
        ubicacion_especifica: str = "",
        periodicidad_dias: int = 90,
        fecha_ultimo_mantenimiento: str = None,
        estado: str = "Activo"
    ):
        """Registra un nuevo equipo validando atributos obligatorios y unicidad (HU-04)."""
        if not codigo or not codigo.strip():
            return None, "El código del equipo es obligatorio."
        if not nombre or not nombre.strip():
            return None, "El nombre del equipo es obligatorio."
        if not marca or not marca.strip():
            return None, "La marca del equipo es obligatoria."
        if not modelo or not modelo.strip():
            return None, "El modelo del equipo es obligatorio."
        if not numero_serie or not numero_serie.strip():
            return None, "El número de serie es obligatorio."
        if not area_id:
            return None, "Debe seleccionar un área de localización."

        try:
            periodicidad = int(periodicidad_dias)
            if periodicidad <= 0:
                return None, "La periodicidad preventiva debe ser mayor a 0 días."
        except (ValueError, TypeError):
            return None, "La periodicidad preventiva debe ser un número entero en días."

        clean_codigo = codigo.strip().upper()
        clean_serie = numero_serie.strip()

        conn = get_db_connection()
        # Verificar unicidad de código y número de serie
        existing = conn.execute("""
            SELECT id FROM equipos 
            WHERE lower(codigo) = lower(?) OR lower(numero_serie) = lower(?);
        """, (clean_codigo, clean_serie)).fetchone()

        if existing:
            conn.close()
            return None, "Ya existe un equipo con ese código o número de serie."

        cursor = conn.cursor()
        ts_now = now_mx_str()
        cursor.execute("""
            INSERT INTO equipos (
                codigo, nombre, marca, modelo, numero_serie, area_id, 
                ubicacion_especifica, periodicidad_dias, fecha_ultimo_mantenimiento, estado,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            clean_codigo,
            nombre.strip(),
            marca.strip(),
            modelo.strip(),
            clean_serie,
            area_id,
            (ubicacion_especifica or "").strip(),
            periodicidad,
            fecha_ultimo_mantenimiento or None,
            estado,
            ts_now,
            ts_now
        ))
        conn.commit()
        eq_id = cursor.lastrowid
        conn.close()
        return EquipmentModel.get_by_id(eq_id), None

    @staticmethod
    def update_equipment(
        equipment_id: int,
        codigo: str,
        nombre: str,
        marca: str,
        modelo: str,
        numero_serie: str,
        area_id: int,
        ubicacion_especifica: str,
        periodicidad_dias: int,
        fecha_ultimo_mantenimiento: str,
        estado: str
    ):
        """Actualiza atributos y periodicidad preventiva del equipo (HU-04)."""
        if not codigo or not codigo.strip():
            return None, "El código del equipo es obligatorio."
        if not nombre or not nombre.strip():
            return None, "El nombre del equipo es obligatorio."
        if not marca or not marca.strip():
            return None, "La marca del equipo es obligatoria."
        if not modelo or not modelo.strip():
            return None, "El modelo del equipo es obligatorio."
        if not numero_serie or not numero_serie.strip():
            return None, "El número de serie es obligatorio."

        try:
            periodicidad = int(periodicidad_dias)
            if periodicidad <= 0:
                return None, "La periodicidad preventiva debe ser mayor a 0 días."
        except (ValueError, TypeError):
            return None, "La periodicidad debe ser un número entero."

        clean_codigo = codigo.strip().upper()
        clean_serie = numero_serie.strip()

        conn = get_db_connection()
        existing = conn.execute("""
            SELECT id FROM equipos 
            WHERE (lower(codigo) = lower(?) OR lower(numero_serie) = lower(?)) AND id != ?;
        """, (clean_codigo, clean_serie, equipment_id)).fetchone()

        if existing:
            conn.close()
            return None, "Otro equipo ya tiene asignado ese código o número de serie."

        conn.execute("""
            UPDATE equipos
            SET codigo = ?, nombre = ?, marca = ?, modelo = ?, numero_serie = ?,
                area_id = ?, ubicacion_especifica = ?, periodicidad_dias = ?,
                fecha_ultimo_mantenimiento = ?, estado = ?, updated_at = ?
            WHERE id = ?;
        """, (
            clean_codigo,
            nombre.strip(),
            marca.strip(),
            modelo.strip(),
            clean_serie,
            area_id,
            (ubicacion_especifica or "").strip(),
            periodicidad,
            fecha_ultimo_mantenimiento or None,
            estado,
            now_mx_str(),
            equipment_id
        ))
        conn.commit()
        conn.close()
        return EquipmentModel.get_by_id(equipment_id), None

    @staticmethod
    def toggle_status(equipment_id: int):
        """
        Cambia el estado del equipo entre 'Activo' e 'Inactivo'.
        CONSERVA REFERENCIAS HISTÓRICAS:
        No elimina registros ni desencadena borrados en tickets históricos (HU-04).
        """
        conn = get_db_connection()
        row = conn.execute("SELECT estado, nombre FROM equipos WHERE id = ?;", (equipment_id,)).fetchone()
        if not row:
            conn.close()
            return None, "Equipo no encontrado."

        nuevo_estado = "Inactivo" if row["estado"] == "Activo" else "Activo"
        conn.execute("""
            UPDATE equipos 
            SET estado = ?, updated_at = ? 
            WHERE id = ?;
        """, (nuevo_estado, now_mx_str(), equipment_id))
        conn.commit()
        conn.close()
        return EquipmentModel.get_by_id(equipment_id), None

    @staticmethod
    def get_equipment_history_tickets(equipment_id: int):
        """Retorna todos los tickets asociados a un equipo para auditoría histórica (HU-04)."""
        conn = get_db_connection()
        query = """
            SELECT t.*, s.nombre_completo AS solicitante_nombre, r.nombre_completo AS responsable_nombre
            FROM tickets t
            JOIN usuarios s ON t.solicitante_id = s.id
            LEFT JOIN usuarios r ON t.responsable_id = r.id
            WHERE t.equipo_id = ?
            ORDER BY t.id DESC;
        """
        rows = conn.execute(query, (equipment_id,)).fetchall()
        conn.close()
        return [dict(r) for r in rows]


class CatalogModel:
    @staticmethod
    def get_categories():
        conn = get_db_connection()
        rows = conn.execute("""
            SELECT clave, valor, descripcion 
            FROM catalogos 
            WHERE tipo = 'categoria_ticket' AND estado = 'Activo'
            ORDER BY valor ASC;
        """).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_all(tipo: str = None):
        conn = get_db_connection()
        query = "SELECT * FROM catalogos WHERE 1=1"
        params = []
        if tipo:
            query += " AND tipo = ?"
            params.append(tipo)
        query += " ORDER BY tipo ASC, valor ASC;"
        rows = conn.execute(query, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(item_id: int):
        conn = get_db_connection()
        row = conn.execute("SELECT * FROM catalogos WHERE id = ?;", (item_id,)).fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def create_item(tipo: str, valor: str, descripcion: str = "", estado: str = "Activo", clave: str = None) -> tuple[dict | None, str | None]:
        """Crea un elemento de catálogo (ej. categoría de ticket) validando duplicados (HU-04)."""
        clean_tipo = (tipo or "categoria_ticket").strip()
        clean_valor = (valor or "").strip()
        clean_desc = (descripcion or "").strip()
        clean_estado = estado if estado in ("Activo", "Inactivo") else "Activo"

        if not clean_valor or len(clean_valor) < 3:
            return None, "El nombre del elemento de catálogo es obligatorio (mínimo 3 caracteres)."

        if clave and clave.strip():
            clean_clave = re.sub(r"[^A-Z0-9_]", "", clave.strip().upper().replace(" ", "_"))
        else:
            clean_clave = re.sub(r"[^A-Z0-9_]", "", clean_valor.upper().replace(" ", "_"))[:24]

        if not clean_clave:
            clean_clave = f"CAT_{int(now_mx().timestamp()) % 10000}"

        conn = get_db_connection()
        try:
            existing = conn.execute(
                "SELECT id FROM catalogos WHERE tipo = ? AND (lower(valor) = lower(?) OR lower(clave) = lower(?));",
                (clean_tipo, clean_valor, clean_clave)
            ).fetchone()
            if existing:
                return None, f"Ya existe un registro en el catálogo con el nombre '{clean_valor}' o clave '{clean_clave}'."

            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO catalogos (tipo, clave, valor, descripcion, estado, created_at)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (clean_tipo, clean_clave, clean_valor, clean_desc, clean_estado, now_mx_str()))
            conn.commit()
            new_id = cursor.lastrowid
            return CatalogModel.get_by_id(new_id), None
        except Exception as e:
            conn.rollback()
            return None, f"Error al registrar en catálogo: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def toggle_status(item_id: int) -> tuple[dict | None, str | None]:
        """Activa o desactiva un elemento de catálogo conservando referencias históricas en tickets (HU-04)."""
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT estado FROM catalogos WHERE id = ?;", (item_id,)).fetchone()
            if not row:
                return None, "Elemento de catálogo no encontrado."
            nuevo_estado = "Inactivo" if row["estado"] == "Activo" else "Activo"
            conn.execute("UPDATE catalogos SET estado = ? WHERE id = ?;", (nuevo_estado, item_id))
            conn.commit()
            return CatalogModel.get_by_id(item_id), None
        except Exception as e:
            conn.rollback()
            return None, f"Error al actualizar estado del catálogo: {str(e)}"
        finally:
            conn.close()

    @staticmethod
    def update_category(cat_id: int, valor: str, descripcion: str = "", estado: str = "Activo", clave: str = None) -> tuple[dict | None, str | None]:
        """Actualiza una categoría de servicio validando unicidad y datos obligatorios (HU-04)."""
        existing_cat = CatalogModel.get_by_id(cat_id)
        if not existing_cat or existing_cat.get("tipo") != "categoria_ticket":
            return None, "Categoría no encontrada."

        clean_valor = (valor or "").strip()
        if not clean_valor or len(clean_valor) < 3:
            return None, "El nombre de la categoría es obligatorio (mínimo 3 caracteres)."

        clean_desc = (descripcion or "").strip()
        clean_estado = estado if estado in ("Activo", "Inactivo") else existing_cat["estado"]
        if clave and clave.strip():
            clean_clave = re.sub(r"[^A-Z0-9_]", "", clave.strip().upper().replace(" ", "_"))
        else:
            clean_clave = existing_cat["clave"]
        if not clean_clave:
            clean_clave = re.sub(r"[^A-Z0-9_]", "", clean_valor.upper().replace(" ", "_"))[:24] or f"CAT_{cat_id}"

        conn = get_db_connection()
        try:
            dup = conn.execute(
                "SELECT id FROM catalogos WHERE tipo = ? AND (lower(valor) = lower(?) OR lower(clave) = lower(?)) AND id != ?;",
                (existing_cat["tipo"], clean_valor, clean_clave, cat_id)
            ).fetchone()
            if dup:
                return None, f"Ya existe otra categoría con el nombre '{clean_valor}' o clave '{clean_clave}'."

            conn.execute("""
                UPDATE catalogos
                SET clave = ?, valor = ?, descripcion = ?, estado = ?
                WHERE id = ?;
            """, (clean_clave, clean_valor, clean_desc, clean_estado, cat_id))
            conn.commit()
            return CatalogModel.get_by_id(cat_id), None
        except Exception as e:
            conn.rollback()
            return None, f"Error al actualizar categoría: {str(e)}"
        finally:
            conn.close()

