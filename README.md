# IngeBot - Universidad Alexander Von Humboldt

IngeBot es un chatbot universitario local con tres capas:

1. Arbol binario de decision (`data/tree.json`) para enrutamiento rapido.
2. Recuperacion semantica (RAG) sobre documentos Markdown en `data/documents`.
3. Generacion de respuesta con Gemini usando la evidencia recuperada.

El proyecto esta pensado para ejecutarse 100% local en desarrollo (FastAPI + frontend simple), sin bases de datos externas.

## Aviso importante

- El contenido de este proyecto es **simulado** para fines academicos.
- No incluyas datos sensibles reales en los documentos ni en respuestas.

## Stack

- Backend: FastAPI
- Frontend: HTML/CSS/JS (sin frameworks)
- Embeddings: `sentence-transformers` (`all-MiniLM-L6-v2`)
- Vector store: ChromaDB local (`data/vector_db`)
- LLM: Gemini API (opcional, via `GEMINI_API_KEY`)

## Estructura principal

```text
app/
  ai/
    gemini_client.py
  api/
    chat_routes.py
  core/
    tree_engine.py
    tree_repository.py
    rule_evaluator.py
    conversation_context.py
    keyword_router.py
  rag/
    embedding_model.py
    chroma_client.py
    retriever.py
  main.py

data/
  tree.json
  documents/
  vector_db/

frontend/
  index.html
  style.css
  script.js
```

## Requisitos

- Python 3.11 o superior
- `pip`

## Instalacion

```bash
python -m venv .venv
```

Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux/macOS:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuracion de entorno (.env)

Crea un archivo `.env` en la raiz del proyecto:

```env
GEMINI_API_KEY=tu_api_key
```

Notas:

- Si falta `GEMINI_API_KEY`, el backend no se cae; responde mensaje de configuracion cuando corresponda.
- Si cambias la key, reinicia el servidor.

## Ejecucion

```bash
uvicorn app.main:app --reload
```

Abrir:

- App web: `http://127.0.0.1:8000/`
- Swagger: `http://127.0.0.1:8000/docs`

## Endpoints

- `GET /health` -> `{"status": "ok"}`
- `GET /` -> frontend
- `POST /chat` -> endpoint conversacional

Request `POST /chat`:

```json
{
  "message": "Hola, necesito matricula",
  "session_id": null
}
```

Response:

```json
{
  "session_id": "...",
  "reply": "...",
  "links": [],
  "handoff": null,
  "useRag": true,
  "debug": null
}
```

## Como responde IngeBot

1. Mantiene sesion en memoria con `session_id`.
2. Evalua reglas del arbol y atajos por palabras clave.
3. Recupera evidencia en Chroma desde `data/documents`.
4. Si hay evidencia suficiente, Gemini redacta respuesta con base en esa evidencia.
5. Si no hay evidencia suficiente, el sistema cae a mensaje seguro y/o handoff del arbol.

## RAG e indexacion

- La indexacion corre en startup con `retriever.index_if_needed()`.
- Si `data/vector_db` ya tiene datos, no reindexa.
- Si `data/documents` esta vacio, no crashea.

Para forzar reindexacion:

Windows PowerShell:

```powershell
Remove-Item -Recurse -Force data/vector_db
```

Linux/macOS:

```bash
rm -rf data/vector_db
```

Luego reinicia el servidor.

## Pruebas recomendadas

1. `GET /health`
2. `GET /`
3. `GET /docs`
4. `POST /chat` con:
   - saludo general (`hola`)
   - academico (`materias`, `horarios`)
   - tramites (`matricula`, `retiro`, `certificado`)
   - TI (`correo`, `wifi`, `lms`)

Casos de prueba de referencia: `tests/tests.md`.

## Problemas comunes

1. **"Gemini no esta configurado"**
   Verifica `.env` y reinicia servidor.

2. **"No se pudo generar respuesta en este momento"**
   Suele ser key invalida, modelo no disponible o problema de red.

3. **No encuentra evidencia de documentos**
   Borra `data/vector_db` y reinicia para reindexar.

4. **Cambios no reflejados en frontend**
   Recarga dura del navegador (Ctrl+F5).
