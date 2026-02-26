"""
Legal Document Analyzer — FastAPI application.

Endpoints:
  GET  /models                              → list available Claude models
  GET  /skills                              → list available legal skills
  POST /parse                               → upload .xlsx/.docx → structured text (no Claude)
  POST /analyze                             → upload file + skill + model → structured JSON
  POST /analyze/stream                      → upload file + skill + model → SSE text stream

  File storage:
  POST /files/upload                        → save file to disk, return file_id + metadata
  GET  /files                               → list all stored files
  DELETE /files/{file_id}                   → delete a stored file + its analyses

  Analysis (persistent results):
  POST /files/{file_id}/analyze             → run analysis, save + return result
  GET  /files/{file_id}/analyses            → list saved analyses metadata for a file
  GET  /files/{file_id}/analyses/{skill_id} → retrieve a specific saved analysis
"""

import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from document_parser import (
    SUPPORTED_EXTENSIONS,
    parse_contract,
    supported_extension,
    validate_contract_file,
)
from models import DEFAULT_MODEL_ID, get_model, list_models
from skills import get_skill, list_skills

load_dotenv()

MAX_DOCUMENT_CHARS = 180_000  # ~45K tokens — well within Claude's 200K context
MAX_OUTPUT_TOKENS = 32_768

UPLOADS_DIR = Path("uploads")
ANALYSES_DIR = UPLOADS_DIR / "analyses"  # analyses/{file_id}/{skill_id}.json


# ---------------------------------------------------------------------------
# JSON Schema helper
# ---------------------------------------------------------------------------

def _make_strict_json_schema(schema: dict) -> dict:
    """
    Aggiunge `additionalProperties: false` a tutti gli oggetti nel JSON Schema
    in modo ricorsivo. Richiesto dall'API Claude per gli structured outputs.
    """
    schema = dict(schema)

    if schema.get("type") == "object" and "properties" in schema:
        schema["additionalProperties"] = False
        schema["properties"] = {
            k: _make_strict_json_schema(v)
            for k, v in schema["properties"].items()
        }

    for compound_key in ("anyOf", "oneOf", "allOf"):
        if compound_key in schema:
            schema[compound_key] = [
                _make_strict_json_schema(s) for s in schema[compound_key]
            ]

    if "items" in schema:
        schema["items"] = _make_strict_json_schema(schema["items"])

    if "$defs" in schema:
        schema["$defs"] = {
            k: _make_strict_json_schema(v)
            for k, v in schema["$defs"].items()
        }

    return schema


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY environment variable is not set.")
    UPLOADS_DIR.mkdir(exist_ok=True)
    ANALYSES_DIR.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="Legal Document Analyzer",
    description="Analizza contratti in formato Excel (.xlsx) e Word (.docx) con skill legali di Claude.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_anthropic_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


_SUPPORTED_EXT_LABEL = " / ".join(sorted(SUPPORTED_EXTENSIONS))


def _load_and_validate_contract(filename: str, file_bytes: bytes) -> tuple[str, dict]:
    """
    Validates and parses a contract file (.xlsx or .docx).
    Returns (document_text, document_metadata).
    Raises HTTPException on any validation error.
    """
    if not filename or not supported_extension(filename):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Formato file non supportato. "
                f"Formati accettati: {_SUPPORTED_EXT_LABEL}"
            ),
        )

    if not validate_contract_file(file_bytes, filename):
        raise HTTPException(
            status_code=422,
            detail="Il file caricato non è valido o è corrotto.",
        )

    try:
        contract = parse_contract(file_bytes, filename)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    document_text = contract.to_text()

    if not document_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Il documento è vuoto o non contiene clausole estraibili.",
        )

    if len(document_text) > MAX_DOCUMENT_CHARS:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Il documento è troppo lungo ({len(document_text):,} caratteri). "
                f"Massimo consentito: {MAX_DOCUMENT_CHARS:,} caratteri."
            ),
        )

    metadata = {
        "title": contract.title,
        "format": contract.source_format,
        "articles": len(contract.articles),
        "clauses": contract.clause_count(),
    }

    return document_text, metadata


def _run_analysis(document_text: str, skill, model) -> dict:
    """Execute Claude analysis and return the parsed result dict."""
    client = get_anthropic_client()

    strict_schema = _make_strict_json_schema(skill.output_model.model_json_schema())

    stream_kwargs: dict = dict(
        model=model.id,
        max_tokens=MAX_OUTPUT_TOKENS,
        system=skill.system_prompt,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Analizza il seguente contratto:\n\n"
                    f"---\n{document_text}\n---"
                ),
            }
        ],
        output_config={"format": {"type": "json_schema", "schema": strict_schema}},
    )

    thinking = model.thinking_config()
    if thinking:
        stream_kwargs["thinking"] = thinking

    try:
        with client.messages.stream(**stream_kwargs) as stream:
            final_message = stream.get_final_message()
    except anthropic.BadRequestError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Errore nella richiesta a Claude: {exc.message}",
        ) from exc

    text_block = next(
        (b for b in final_message.content if b.type == "text"), None
    )
    if text_block is None:
        raise HTTPException(
            status_code=500,
            detail="Claude non ha prodotto output testuale. Riprova.",
        )

    try:
        parsed = skill.output_model.model_validate_json(text_block.text)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"L'output di Claude non corrisponde allo schema atteso: {exc}",
        ) from exc

    return {
        "parsed": parsed,
        "usage": {
            "input_tokens": final_message.usage.input_tokens,
            "output_tokens": final_message.usage.output_tokens,
        },
    }


# ---------------------------------------------------------------------------
# POST /parse  — parsing only, NO Claude API call
# ---------------------------------------------------------------------------

@app.post(
    "/parse",
    summary="Estrai testo strutturato da un contratto (senza analisi Claude)",
    response_description="Testo estratto e metadati del documento, senza chiamare Claude.",
)
async def parse_document(
    file: UploadFile = File(
        ...,
        description=f"Contratto da analizzare ({_SUPPORTED_EXT_LABEL})",
    ),
):
    """
    Estrae e restituisce il testo strutturato dal contratto caricato,
    **senza chiamare Claude**. Utile per debug e validazione del parsing.
    """
    if not file.filename or not supported_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Formato non supportato. Accettati: {_SUPPORTED_EXT_LABEL}",
        )

    file_bytes = await file.read()

    if not validate_contract_file(file_bytes, file.filename):
        raise HTTPException(
            status_code=422,
            detail="Il file caricato non è valido o è corrotto.",
        )

    try:
        contract = parse_contract(file_bytes, file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    document_text = contract.to_text()

    articles_detail = [
        {
            "article_id": art.article_id,
            "title": art.title,
            "clause_count": len(art.clauses),
            "clauses": [
                {"clause_id": c.clause_id, "text_preview": c.text[:120]}
                for c in art.clauses
            ],
        }
        for art in contract.articles
    ]

    return {
        "filename": file.filename,
        "document": {
            "title": contract.title,
            "format": contract.source_format,
            "articles": len(contract.articles),
            "clauses": contract.clause_count(),
            "total_chars": len(document_text),
        },
        "articles": articles_detail,
        "text": document_text,
    }


# ---------------------------------------------------------------------------
# GET /models
# ---------------------------------------------------------------------------

@app.get(
    "/models",
    summary="Lista modelli Claude disponibili",
)
def get_models():
    return {"models": list_models(), "default": DEFAULT_MODEL_ID}


# ---------------------------------------------------------------------------
# GET /skills
# ---------------------------------------------------------------------------

@app.get(
    "/skills",
    summary="Lista skill legali disponibili",
)
def get_skills():
    return {"skills": list_skills()}


# ---------------------------------------------------------------------------
# POST /analyze  — structured JSON output (upload per request)
# ---------------------------------------------------------------------------

@app.post(
    "/analyze",
    summary="Analizza un contratto caricato (output strutturato)",
)
async def analyze_document(
    file: UploadFile = File(..., description="Contratto in formato Excel (.xlsx) o Word (.docx)"),
    skill_id: str = Form(..., description="ID della skill legale da applicare"),
    model_id: str = Form(
        default=DEFAULT_MODEL_ID,
        description="ID del modello Claude da usare",
    ),
):
    skill = get_skill(skill_id)
    if skill is None:
        raise HTTPException(
            status_code=400,
            detail=f"Skill '{skill_id}' non trovata. Usa GET /skills per vedere quelle disponibili.",
        )

    model = get_model(model_id)
    if model is None:
        raise HTTPException(
            status_code=400,
            detail=f"Modello '{model_id}' non disponibile. Usa GET /models per vedere quelli disponibili.",
        )

    file_bytes = await file.read()
    document_text, metadata = _load_and_validate_contract(file.filename or "", file_bytes)

    result = _run_analysis(document_text, skill, model)

    return {
        "skill_id": skill.id,
        "skill_name": skill.name,
        "model_id": model.id,
        "model_name": model.name,
        "filename": file.filename,
        "document": metadata,
        "analysis": result["parsed"].model_dump(),
        "usage": result["usage"],
    }


# ---------------------------------------------------------------------------
# POST /analyze/stream  — SSE text stream
# ---------------------------------------------------------------------------

@app.post(
    "/analyze/stream",
    summary="Analizza un contratto (streaming testuale SSE)",
)
async def analyze_document_stream(
    file: UploadFile = File(...),
    skill_id: str = Form(...),
    model_id: str = Form(default=DEFAULT_MODEL_ID),
):
    skill = get_skill(skill_id)
    if skill is None:
        raise HTTPException(status_code=400, detail=f"Skill '{skill_id}' non trovata.")

    model = get_model(model_id)
    if model is None:
        raise HTTPException(status_code=400, detail=f"Modello '{model_id}' non disponibile.")

    file_bytes = await file.read()
    document_text, _ = _load_and_validate_contract(file.filename or "", file_bytes)

    async def token_generator():
        client = get_anthropic_client()

        stream_kwargs: dict = dict(
            model=model.id,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=skill.system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Analizza il seguente contratto:\n\n"
                        f"---\n{document_text}\n---"
                    ),
                }
            ],
        )
        thinking = model.thinking_config()
        if thinking:
            stream_kwargs["thinking"] = thinking

        with client.messages.stream(**stream_kwargs) as stream:
            for text in stream.text_stream:
                escaped = text.replace("\n", "\\n")
                yield f"data: {escaped}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        token_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# File storage endpoints
# ---------------------------------------------------------------------------

@app.post(
    "/files/upload",
    summary="Carica e salva un contratto sul server",
)
async def upload_file(
    file: UploadFile = File(..., description=f"Contratto ({_SUPPORTED_EXT_LABEL})"),
):
    """
    Salva il file caricato nella cartella `uploads/` e restituisce un `file_id`
    che può essere usato per analisi successive senza ricaricare il documento.
    """
    if not file.filename or not supported_extension(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Formato non supportato. Accettati: {_SUPPORTED_EXT_LABEL}",
        )

    file_bytes = await file.read()

    if not validate_contract_file(file_bytes, file.filename):
        raise HTTPException(
            status_code=422,
            detail="Il file non è valido o è corrotto.",
        )

    file_id = str(uuid.uuid4())
    ext = Path(file.filename).suffix.lower()
    stored_path = UPLOADS_DIR / f"{file_id}{ext}"
    stored_path.write_bytes(file_bytes)

    meta = {
        "file_id": file_id,
        "original_name": file.filename,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "size": len(file_bytes),
        "extension": ext,
    }
    (UPLOADS_DIR / f"{file_id}.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False), encoding="utf-8"
    )

    return meta


@app.get(
    "/files",
    summary="Lista dei contratti salvati",
)
def list_files():
    """Restituisce tutti i file caricati, ordinati per data di upload decrescente."""
    files = []
    for meta_path in UPLOADS_DIR.glob("*.meta.json"):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            files.append(meta)
        except (json.JSONDecodeError, OSError):
            continue
    files.sort(key=lambda f: f.get("uploaded_at", ""), reverse=True)
    return {"files": files}


@app.delete(
    "/files/{file_id}",
    summary="Elimina un contratto salvato",
)
def delete_file(file_id: str):
    """Elimina il file e i relativi metadati dalla cartella `uploads/`."""
    meta_path = UPLOADS_DIR / f"{file_id}.meta.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="File non trovato.")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    ext = meta.get("extension", "")
    stored_path = UPLOADS_DIR / f"{file_id}{ext}"

    if stored_path.exists():
        stored_path.unlink()
    meta_path.unlink()

    # Also remove all saved analyses for this file
    analysis_dir = ANALYSES_DIR / file_id
    if analysis_dir.exists():
        import shutil
        shutil.rmtree(analysis_dir)

    return {"deleted": file_id}


@app.post(
    "/files/{file_id}/analyze",
    summary="Analizza un contratto salvato",
)
async def analyze_stored_file(
    file_id: str,
    skill_id: str = Form(..., description="ID della skill legale da applicare"),
    model_id: str = Form(
        default=DEFAULT_MODEL_ID,
        description="ID del modello Claude da usare",
    ),
):
    """
    Analizza un contratto già salvato sul server tramite il suo `file_id`.
    Equivalente a /analyze ma senza dover ricaricare il file.
    """
    meta_path = UPLOADS_DIR / f"{file_id}.meta.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="File non trovato.")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    ext = meta.get("extension", "")
    stored_path = UPLOADS_DIR / f"{file_id}{ext}"

    if not stored_path.exists():
        raise HTTPException(status_code=404, detail="File non trovato sul disco.")

    skill = get_skill(skill_id)
    if skill is None:
        raise HTTPException(
            status_code=400,
            detail=f"Skill '{skill_id}' non trovata. Usa GET /skills per vedere quelle disponibili.",
        )

    model = get_model(model_id)
    if model is None:
        raise HTTPException(
            status_code=400,
            detail=f"Modello '{model_id}' non disponibile. Usa GET /models per vedere quelli disponibili.",
        )

    file_bytes = stored_path.read_bytes()
    document_text, doc_metadata = _load_and_validate_contract(
        meta["original_name"], file_bytes
    )

    result = _run_analysis(document_text, skill, model)

    response = {
        "skill_id": skill.id,
        "skill_name": skill.name,
        "model_id": model.id,
        "model_name": model.name,
        "file_id": file_id,
        "filename": meta["original_name"],
        "document": doc_metadata,
        "analysis": result["parsed"].model_dump(),
        "usage": result["usage"],
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
    }

    # Persist the result so it can be retrieved later without re-running the API
    analysis_dir = ANALYSES_DIR / file_id
    analysis_dir.mkdir(parents=True, exist_ok=True)
    (analysis_dir / f"{skill.id}.json").write_text(
        json.dumps(response, ensure_ascii=False), encoding="utf-8"
    )

    return response


# ---------------------------------------------------------------------------
# GET /files/{file_id}/analyses  — list saved analyses for a file
# ---------------------------------------------------------------------------

@app.get(
    "/files/{file_id}/analyses",
    summary="Lista analisi salvate per un contratto",
)
def list_file_analyses(file_id: str):
    """
    Restituisce i metadati di tutte le analisi già eseguite e salvate
    per il contratto indicato (senza il payload completo dell'analisi).
    """
    meta_path = UPLOADS_DIR / f"{file_id}.meta.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail="File non trovato.")

    analysis_dir = ANALYSES_DIR / file_id
    if not analysis_dir.exists():
        return {"file_id": file_id, "analyses": []}

    analyses = []
    for path in analysis_dir.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            analyses.append({
                "skill_id": data.get("skill_id"),
                "skill_name": data.get("skill_name"),
                "model_id": data.get("model_id"),
                "model_name": data.get("model_name"),
                "analyzed_at": data.get("analyzed_at"),
            })
        except (json.JSONDecodeError, OSError):
            continue

    analyses.sort(key=lambda a: a.get("analyzed_at") or "", reverse=True)
    return {"file_id": file_id, "analyses": analyses}


# ---------------------------------------------------------------------------
# GET /files/{file_id}/analyses/{skill_id}  — retrieve a specific saved analysis
# ---------------------------------------------------------------------------

@app.get(
    "/files/{file_id}/analyses/{skill_id}",
    summary="Recupera un'analisi salvata",
)
def get_file_analysis(file_id: str, skill_id: str):
    """
    Restituisce il risultato completo di un'analisi già eseguita e salvata,
    identico a quello originariamente prodotto da POST /files/{file_id}/analyze.
    """
    analysis_path = ANALYSES_DIR / file_id / f"{skill_id}.json"
    if not analysis_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Analisi '{skill_id}' non trovata per il file '{file_id}'.",
        )
    try:
        return json.loads(analysis_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise HTTPException(
            status_code=500, detail="Errore nella lettura dell'analisi salvata."
        ) from exc


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)
