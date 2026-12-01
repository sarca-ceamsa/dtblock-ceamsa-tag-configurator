# PlatGDIA CEAMSA Tag Configurator DTBlock

Interfaz web interactiva para explorar, seleccionar y configurar los tags OPC UA del sistema CEAMSA. Actúa como el punto central de configuración sirviendo el archivo `Tags.json` a los colectores (`platgdia-ceamsa-collector`, `platgdia-ceamsa-api-collector`) y al resto de DTBlocks que lo requieran.

---

## 🛠️ Instalación y ejecución local

### 1. Entorno virtual e instalación
```bash
python -m venv .venv
source .venv/bin/activate  # En Linux/macOS
# .venv\Scripts\activate   # En Windows PowerShell

pip install -r src/requirements.txt
```

### 2. Ejecutar la aplicación
```bash
cd src
python app.py
```
La interfaz estará disponible en `http://localhost:9000`.

---

## 🐳 Despliegue con Docker

```bash
docker build -t platgdia-ceamsa-tag-configurator .
docker run -p 9000:9000 -v tag_data:/app/data platgdia-ceamsa-tag-configurator
```

---

## 📡 Endpoints principales

| Ruta | Método | Descripción |
|---|---|---|
| `/` | GET | Interfaz web de búsqueda y selección de tags |
| `/Tags.json` | GET | Archivo JSON con los tags activos seleccionados |
| `/api/save` | POST | Guardar la configuración de tags seleccionados |
| `/api/all_tags` | GET | Catálogo completo de tags disponibles |

---

## 🌐 Puerto expuesto y volúmenes

* **Puerto HTTP:** `9000`
* **Volumen persistente:** `/app/data` (almacena el archivo `Tags.json` resultante).
