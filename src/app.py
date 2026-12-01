from flask import Flask, jsonify, request, render_template, send_file
import json
import os
import pymysql

app = Flask(__name__)

ALL_TAGS_FILE = "/app/all_tags.json"
SELECTED_TAGS_FILE = "/app/data/Tags.json"

def load_all_tags():
    try:
        with open(ALL_TAGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data[0]["ListaVariables"]
    except FileNotFoundError:
        app.logger.error(f"all_tags.json no encontrado en {ALL_TAGS_FILE}")
        return []
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        app.logger.error(f"Error leyendo all_tags.json: {e}")
        return []

def load_selected_tags():
    if os.path.exists(SELECTED_TAGS_FILE):
        with open(SELECTED_TAGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_selected_tags(tags: dict):
    try:
        os.makedirs(os.path.dirname(SELECTED_TAGS_FILE), exist_ok=True)
        with open(SELECTED_TAGS_FILE, "w", encoding="utf-8") as f:
            json.dump(tags, f, indent=2, ensure_ascii=False)
        app.logger.info(f"Tags guardados correctamente: {len(tags)} tags en {SELECTED_TAGS_FILE}")
    except Exception as e:
        app.logger.error(f"ERROR guardando Tags.json en {SELECTED_TAGS_FILE}: {e}")
        raise

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/tags", methods=["GET"])
def get_all_tags():
    """Devuelve todos los tags disponibles con filtros opcionales"""
    tags = load_all_tags()
    selected = load_selected_tags()

    nivel1 = request.args.get("nivel1", "").strip()
    nivel2 = request.args.get("nivel2", "").strip()
    nivel3 = request.args.get("nivel3", "").strip()
    search = request.args.get("search", "").strip().lower()

    if nivel1:
        tags = [t for t in tags if t.get("NIVEL1", "") == nivel1]
    if nivel2:
        tags = [t for t in tags if t.get("NIVEL2", "") == nivel2]
    if nivel3:
        tags = [t for t in tags if t.get("NIVEL3", "") == nivel3]
    if search:
        tags = [t for t in tags if
                search in t.get("DESCRIPT", "").lower() or
                search in t.get("TAG", "").lower() or
                search in t.get("NIVEL1", "").lower() or
                search in t.get("NIVEL2", "").lower() or
                search in t.get("NIVEL3", "").lower()]

    selected_ids = set(selected.values())
    result = []
    for t in tags:
        node_id = f"ns=2;s={t['TAG']}"
        result.append({
            "pk": t["PK"],
            "nivel1": t.get("NIVEL1", ""),
            "nivel2": t.get("NIVEL2", ""),
            "nivel3": t.get("NIVEL3", ""),
            "descript": t.get("DESCRIPT", "").strip(),
            "tag": t["TAG"],
            "node_id": node_id,
            "uom": t.get("UOM", ""),
            "selected": node_id in selected_ids
        })

    return jsonify(result)

@app.route("/api/filters", methods=["GET"])
def get_filters():
    """Devuelve los valores únicos de NIVEL1, NIVEL2, NIVEL3 para los filtros"""
    tags = load_all_tags()
    nivel1s = sorted(set(t.get("NIVEL1", "") for t in tags if t.get("NIVEL1")))
    nivel2s = sorted(set(t.get("NIVEL2", "") for t in tags if t.get("NIVEL2")))
    nivel3s = sorted(set(t.get("NIVEL3", "") for t in tags if t.get("NIVEL3")))
    return jsonify({"nivel1": nivel1s, "nivel2": nivel2s, "nivel3": nivel3s})

@app.route("/api/selected", methods=["GET"])
def get_selected():
    """Devuelve los tags actualmente seleccionados"""
    return jsonify(load_selected_tags())

@app.route("/api/select", methods=["POST"])
def select_tag():
    """Selecciona un tag (añade al JSON)"""
    data = request.json
    pk = data.get("pk")
    descript = data.get("descript", "").strip()
    tag = data.get("tag")

    if not tag:
        return jsonify({"error": "Falta el campo tag"}), 400

    # Generar nombre clave limpio desde la descripción
    name = data.get("name") or _generate_name(descript, tag)
    node_id = f"ns=2;s={tag}"

    selected = load_selected_tags()
    selected[name] = node_id
    try:
        save_selected_tags(selected)
    except Exception as e:
        return jsonify({"error": f"No se pudo guardar: {e}"}), 500

    return jsonify({"ok": True, "name": name, "node_id": node_id})

@app.route("/api/deselect", methods=["POST"])
def deselect_tag():
    """Deselecciona un tag (elimina del JSON)"""
    data = request.json
    tag = data.get("tag")
    node_id = f"ns=2;s={tag}"

    selected = load_selected_tags()
    selected = {k: v for k, v in selected.items() if v != node_id}
    save_selected_tags(selected)

    return jsonify({"ok": True})

@app.route("/api/rename", methods=["POST"])
def rename_tag():
    """Renombra la clave de un tag seleccionado"""
    data = request.json
    old_name = data.get("old_name")
    new_name = data.get("new_name", "").strip()

    if not old_name or not new_name:
        return jsonify({"error": "Faltan campos"}), 400

    selected = load_selected_tags()
    if old_name not in selected:
        return jsonify({"error": "Tag no encontrado"}), 404

    selected[new_name] = selected.pop(old_name)
    save_selected_tags(selected)

    return jsonify({"ok": True})

@app.route("/Tags.json")
def serve_tags():
    """Sirve el Tags.json seleccionado para el Collector"""
    if not os.path.exists(SELECTED_TAGS_FILE):
        return jsonify({}), 200
    return send_file(SELECTED_TAGS_FILE, mimetype="application/json")

def clear_database():
    """Limpia la tabla opcua_data y predicted_data de MariaDB"""
    try:
        conn = pymysql.connect(
            host=os.getenv("DB_HOST", "mariadb_ph"),
            user=os.getenv("DB_USER", "ceamsa_user"),
            password=os.getenv("DB_PASSWORD", "admin"),
            database=os.getenv("DB_NAME", "platgdia_ceamsa"),
            connect_timeout=5
        )
        with conn.cursor() as cursor:
            cursor.execute("TRUNCATE TABLE opcua_data")
            cursor.execute("TRUNCATE TABLE predicted_data")
        conn.commit()
        conn.close()
        app.logger.info("Base de datos limpiada correctamente")
        return True
    except Exception as e:
        app.logger.error(f"Error limpiando base de datos: {e}")
        return False

@app.route("/api/clear", methods=["POST"])
def clear_tags():
    """Borra toda la configuración de tags y limpia la base de datos"""
    save_selected_tags({})
    db_ok = clear_database()
    return jsonify({"ok": True, "db_cleared": db_ok})

@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Devuelve estadísticas generales"""
    all_tags = load_all_tags()
    selected = load_selected_tags()
    return jsonify({
        "total": len(all_tags),
        "selected": len(selected)
    })

def _generate_name(descript: str, tag: str) -> str:
    """Genera un nombre clave limpio desde la descripción o el tag"""
    if descript:
        # Usar parte final de la descripción, limpiando caracteres especiales
        name = descript.split("]")[0] if "[" in descript else descript
        name = name.strip().replace(" ", "_").replace("/", "_").replace("-", "_")
        name = "".join(c for c in name if c.isalnum() or c == "_")
        name = name[:50]  # Máximo 50 caracteres
        if name:
            return name
    # Fallback: última parte del TAG
    return tag.split(".")[-1][:50]

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000, debug=False)
