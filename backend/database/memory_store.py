import uuid

from .connection import get_connection


def save_upload_context(content_type: str, context: str) -> str:
    """Store extracted upload context under a short token to avoid re-sending large payloads."""
    context_id = uuid.uuid4().hex
    conn = get_connection()
    conn.execute(
        "INSERT INTO upload_cache (id, content_type, context) VALUES (?, ?, ?)",
        (context_id, content_type, context),
    )
    conn.execute(
        "DELETE FROM upload_cache WHERE id IN "
        "(SELECT id FROM upload_cache ORDER BY created_at DESC LIMIT -1 OFFSET 50)"
    )
    conn.commit()
    return context_id


def get_upload_context(context_id: str):
    conn = get_connection()
    row = conn.execute(
        "SELECT content_type, context FROM upload_cache WHERE id = ?",
        (context_id,),
    ).fetchone()
    if row:
        return {"content_type": row["content_type"], "context": row["context"]}
    return None


def save_memory_summary(session_id, summary):
    """Save or update a summary for a completed session."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO memory_summaries (session_id, summary) VALUES (?, ?) "
        "ON CONFLICT(session_id) DO UPDATE SET summary = excluded.summary",
        (session_id, summary),
    )
    conn.commit()


def get_recent_memory_summaries(exclude_session_id=None, limit=5):
    """Retrieve the most recent N session summaries for long-term context."""
    conn = get_connection()
    if exclude_session_id:
        rows = conn.execute(
            "SELECT ms.summary, s.title FROM memory_summaries ms "
            "JOIN sessions s ON ms.session_id = s.id "
            "WHERE ms.session_id != ? "
            "ORDER BY ms.created_at DESC LIMIT ?",
            (exclude_session_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT ms.summary, s.title FROM memory_summaries ms "
            "JOIN sessions s ON ms.session_id = s.id "
            "ORDER BY ms.created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
