import asyncio
from contextlib import asynccontextmanager
import os

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .database.db_manager import (
    create_session,
    delete_session,
    get_all_sessions,
    get_chat_history,
    get_user_name,
    init_db,
    prepare_chat_turn,
    save_message,
    save_upload_context,
    set_user_name,
)
from .schemas import ChatRequest, ProfileUpdate, SessionCreate
from .utils.ai_assistant import (
    _ASYNC_HTTP_CLIENT,
    _SYNC_HTTP_CLIENT,
    astream_chat_response,
    warmup_ai_clients,
)
from .utils.media import MAX_UPLOAD_BYTES, process_uploaded_file
from .utils.profile import extract_user_name
from .utils.static_files import mount_static_frontend


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        init_db()
        warmup_ai_clients()
        print("[OK] DiagnoLens database & AI clients initialized successfully")
    except Exception as e:
        print(f"[ERROR] Startup initialization error: {str(e)}")
        raise
    yield
    try:
        _SYNC_HTTP_CLIENT.close()
        await _ASYNC_HTTP_CLIENT.aclose()
    except Exception:
        pass


app = FastAPI(
    title="DiagnoLens API",
    version="1.0.0",
    description="Clinical Diagnostic Intelligence API for medical PDF/scan ingestion, session management, and streaming SSE diagnostic responses.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/profile", tags=["Profile"], summary="Get stored user profile name")
def get_profile():
    return {"name": get_user_name()}


@app.post("/api/profile", tags=["Profile"], summary="Save or update user profile name")
def update_profile(profile: ProfileUpdate):
    clean_name = profile.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Name cannot be empty.")
    return {"name": set_user_name(clean_name)}


@app.post("/api/sessions", tags=["Sessions"], summary="Create a new chat session")
def new_session(session: SessionCreate):
    return {"session_id": create_session(session.title)}


@app.get("/api/sessions", tags=["Sessions"], summary="List all chat sessions")
def list_sessions():
    return {"sessions": get_all_sessions()}


@app.get("/api/sessions/{session_id}/history", tags=["Sessions"], summary="Get message history for a session")
def get_history(session_id: int):
    return {"history": get_chat_history(session_id)}


@app.delete("/api/sessions/{session_id}", tags=["Sessions"], summary="Delete a chat session")
def delete_chat_session(session_id: int):
    delete_session(session_id)
    return {"status": "deleted"}


@app.post("/api/upload", tags=["Documents & Scans"], summary="Upload and process a medical PDF or image")
async def upload_file(file: UploadFile = File(...)):
    """Extract and optimize content from medical images and PDFs."""
    try:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File exceeds 15 MB size limit.")
        file_ext = os.path.splitext(file.filename or "")[1].lower()
        try:
            content_type, extracted_context = await asyncio.to_thread(
                process_uploaded_file, content, file_ext
            )
        except ValueError as ve:
            raise HTTPException(status_code=400, detail=str(ve))

        context_id = await asyncio.to_thread(save_upload_context, content_type, extracted_context)
        return {
            "status": "success",
            "content_type": content_type,
            "context_id": context_id,
            "context": extracted_context,
            "filename": file.filename,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat", tags=["Diagnostic Chat"], summary="Stream medical AI analysis over Server-Sent Events (SSE)")
async def chat_endpoint(request: ChatRequest, background_tasks: BackgroundTasks):
    turn = await asyncio.to_thread(
        prepare_chat_turn,
        session_id=request.session_id,
        user_message=request.message,
        context=request.context,
        content_type=request.content_type,
        context_id=request.context_id,
        memory_limit=5,
    )
    session_id = turn["session_id"]
    detected_name = extract_user_name(request.message, awaiting_name=not bool(turn["user_name"]))
    saved_name = await asyncio.to_thread(set_user_name, detected_name) if detected_name else turn["user_name"]

    async def sse_event_generator():
        yield f"data: SESSION_ID:{session_id}\n\n"
        if detected_name and saved_name:
            yield f"data: USER_NAME:{saved_name}\n\n"
            greeting = (
                f"Nice to meet you, **{saved_name}**! I'll remember your name for our consultations. "
                "Feel free to ask any health or medical question, or attach a lab report or diagnostic scan."
            )
            yield f"data: {greeting}\n\n"
            background_tasks.add_task(save_message, session_id, "assistant", greeting)
            yield "data: [DONE]\n\n"
            return

        full_response_parts = []
        async for chunk in astream_chat_response(
            chat_history=turn["chat_history"],
            context=turn["current_context"],
            content_type=turn["current_content_type"],
            user_text=request.message,
            long_term_memories=turn["long_term_memories"],
            analysis_depth=request.analysis_depth,
            include_differential=request.include_differential,
            patient_friendly=request.patient_friendly,
            has_new_image=turn["has_new_image"],
            user_name=saved_name,
        ):
            full_response_parts.append(chunk)
            yield f"data: {chunk.replace(chr(10), chr(13))}\n\n"

        background_tasks.add_task(save_message, session_id, "assistant", "".join(full_response_parts))
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        sse_event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@app.get("/health", tags=["System"], summary="Lightweight service health check")
@app.head("/health", include_in_schema=False)
def health_check():
    """Lightweight health check for Render/Railway and keep-alive pingers."""
    return {"status": "healthy"}


mount_static_frontend(app)
