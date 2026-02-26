# Arquitectura de IngeBot

## 1. Vision general

IngeBot usa una arquitectura por capas:

1. **Enrutamiento determinista** con arbol binario (`data/tree.json`).
2. **Recuperacion semantica (RAG)** sobre documentos Markdown (`data/documents`).
3. **Generacion conversacional** con Gemini usando evidencia recuperada.

El objetivo es combinar control y trazabilidad (arbol) con flexibilidad de lenguaje natural (IA).

## 2. Capas del sistema

### 2.1 API (FastAPI)

- Archivo principal: `app/main.py`
- Rutas de chat: `app/api/chat_routes.py`
- Endpoints:
  - `GET /health`
  - `GET /`
  - `POST /chat`
  - `GET /docs`

### 2.2 Core (logica de negocio)

- `tree_repository.py`: carga y valida `tree.json`.
- `tree_engine.py`: recorre el arbol y decide el nodo final.
- `rule_evaluator.py`: reglas booleanas por keywords/comandos/contexto.
- `conversation_context.py`: estado por sesion (`session_id`, `topic`, nodo actual, etc.).
- `keyword_router.py`: atajos por palabras/frases a nodos del arbol.

### 2.3 RAG

- `embedding_model.py`: embeddings con `sentence-transformers`.
- `chroma_client.py`: persistencia en Chroma local (`data/vector_db`).
- `retriever.py`: lectura de `.md`, chunking, indexacion y recuperacion.

### 2.4 IA (Gemini)

- `app/ai/gemini_client.py`
- Usa `GEMINI_API_KEY` desde `.env`.
- Construye prompt con evidencia recuperada y devuelve respuesta de lenguaje natural.

### 2.5 Frontend

- `frontend/index.html`, `frontend/style.css`, `frontend/script.js`
- Chat simple tipo burbujas.
- Guarda `session_id` en `localStorage`.

## 3. Flujo de arranque

Al iniciar `uvicorn app.main:app --reload`:

1. Se carga y valida `data/tree.json`.
2. Se instancia `RuleEvaluator` y `TreeEngine`.
3. Se instancia RAG (`EmbeddingModel`, `ChromaStore`, `Retriever`).
4. `retriever.index_if_needed()` indexa documentos solo si el indice esta vacio.
5. Se inyectan `ENGINE` y `RETRIEVER` en `chat_routes`.

## 4. Flujo de una solicitud /chat

1. Llega `message` y `session_id` (opcional).
2. Si no hay sesion, se crea una nueva (`uuid4`).
3. `TreeEngine.handle_message()`:
   - procesa `/start` y `/menu`
   - detecta `topic`
   - aplica keyword jump (si corresponde)
   - recorre decisiones hasta una hoja (`AnswerNode`)
4. API decide respuesta final:
   - recupera evidencia en Chroma por `topic` (y fallback global)
   - si hay evidencia suficiente, Gemini redacta respuesta
   - si no hay evidencia, conserva respuesta del arbol/fallback seguro
5. Respuesta estandar:
   - `session_id`, `reply`, `links`, `handoff`, `useRag`, `debug?`

## 5. Gestion de estado y sesiones

- Las sesiones viven en memoria: `SESSIONS: dict[str, ConversationContext]`.
- El contexto incluye:
  - `current_node_id`
  - `topic`
  - `last_question`
  - `data`
- `/menu` y `/start` resetean el contexto al root.

## 6. Modelo de datos del arbol

- `DecisionNode`: `id`, `type`, `text`, `rule`, `yes`, `no`
- `AnswerNode`: `id`, `type`, `text`, `links`, `handoff`, `useRag`

Validaciones clave:

- `rootId` obligatorio
- ids unicos
- referencias `yes/no` validas
- tipos validos (`decision`/`answer`)
- deteccion de ciclos

## 7. Estrategia de robustez

- Fallback seguro cuando no hay evidencia.
- Manejo de error de red/API en Gemini sin caida del servidor.
- Persistencia local de vectores (sobrevive reinicios).
- `debug` opcional para trazabilidad de rutas y evidencia.

## 8. Extensibilidad

Se puede extender sin reescribir todo:

- agregar reglas en `RuleEvaluator`
- agregar atajos en `KeywordRouter`
- agregar nodos/hojas en `tree.json`
- agregar documentos en `data/documents`
- cambiar modelo Gemini en `GeminiClient`

## 9. Principios de diseno

- **Simpleza:** componentes pequenos y desacoplados.
- **Control:** arbol define estructura de atencion.
- **Evidencia primero:** respuestas basadas en documentos.
- **Fallback seguro:** no inventar informacion.
