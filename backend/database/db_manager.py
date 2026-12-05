import datetime

from .connection import get_connection, init_db
from .memory_store import (
    get_recent_memory_summaries,
    get_upload_context,
    get_user_name,
    save_memory_summary,
    save_upload_context,
    set_user_name,
)


def create_session(title=None):
    if not title:
        title = f"Chat {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}"
    conn = get_connection()
    c = conn.cursor()
    c.execute("INSERT INTO sessions (title) VALUES (?)", (title,))
    session_id = c.lastrowid
    conn.commit()
    return session_id


def update_session_context(session_id, context, content_type):
    conn = get_connection()
    conn.execute(
        "UPDATE sessions SET last_context = ?, last_content_type = ? WHERE id = ?",
        (context, content_type, session_id),
    )
    conn.commit()


def get_session_context(session_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT last_context, last_content_type FROM sessions WHERE id = ?",
        (session_id,),
    ).fetchone()
    if row:
        return {"context": row["last_context"], "content_type": row["last_content_type"]}
    return {"context": None, "content_type": None}


def save_message(session_id, role, content, image=None):
    conn = get_connection()
    conn.execute(
        "INSERT INTO messages (session_id, role, content, image) VALUES (?, ?, ?, ?)",
        (session_id, role, content, image),
    )
    conn.commit()


def get_chat_history(session_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT role, content, image FROM messages WHERE session_id = ? ORDER BY created_at ASC, id ASC",
        (session_id,),
    ).fetchall()
    return [
        {"role": r["role"], "content": r["content"], **({"image": r["image"]} if r["image"] else {})}
        for r in rows
    ]


def get_all_sessions():
    conn = get_connection()
    rows = conn.execute("SELECT id, title, created_at FROM sessions ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


def delete_session(session_id):
    conn = get_connection()
    conn.execute("DELETE FROM memory_summaries WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()


def update_session_title(session_id, title):
    conn = get_connection()
    conn.execute("UPDATE sessions SET title = ? WHERE id = ?", (title, session_id))
    conn.commit()


def prepare_chat_turn(
    session_id,
    user_message: str,
    context=None,
    content_type=None,
    context_id=None,
    memory_limit: int = 5,
):
    """Execute pre-LLM session, context, history, and memory queries in one transaction."""
    conn = get_connection()
    c = conn.cursor()

    if context_id and not context:
        cached = c.execute(
            "SELECT content_type, context FROM upload_cache WHERE id = ?",
            (context_id,),
        ).fetchone()
        if cached:
            context = cached["context"]
            content_type = cached["content_type"]

    if not session_id:
        title = (user_message[:30] + "...") if user_message else "Medical Upload..."
        c.execute("INSERT INTO sessions (title) VALUES (?)", (title,))
        session_id = c.lastrowid

    has_new_image = bool(context and content_type == "image")
    if context and content_type:
        c.execute(
            "UPDATE sessions SET last_context = ?, last_content_type = ? WHERE id = ?",
            (context, content_type, session_id),
        )
        current_context = context
        current_content_type = content_type
    else:
        stored = c.execute(
            "SELECT last_context, last_content_type FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        current_context = stored["last_context"] if stored else None
        current_content_type = stored["last_content_type"] if stored else None

    c.execute(
        "INSERT INTO messages (session_id, role, content, image) VALUES (?, ?, ?, ?)",
        (session_id, "user", user_message, None),
    )

    history_rows = c.execute(
        "SELECT role, content, image FROM messages WHERE session_id = ? ORDER BY created_at ASC, id ASC",
        (session_id,),
    ).fetchall()
    chat_history = [
        {"role": r["role"], "content": r["content"], **({"image": r["image"]} if r["image"] else {})}
        for r in history_rows
    ]

    memory_rows = c.execute(
        "SELECT ms.summary, s.title FROM memory_summaries ms "
        "JOIN sessions s ON ms.session_id = s.id "
        "WHERE ms.session_id != ? "
        "ORDER BY ms.created_at DESC LIMIT ?",
        (session_id, memory_limit),
    ).fetchall()

    profile_row = c.execute("SELECT name FROM user_profile WHERE id = 1").fetchone()
    user_name = profile_row["name"] if profile_row and profile_row["name"] else None

    conn.commit()
    return {
        "session_id": session_id,
        "user_name": user_name,
        "current_context": current_context,
        "current_content_type": current_content_type,
        "has_new_image": has_new_image,
        "chat_history": chat_history,
        "long_term_memories": [dict(r) for r in memory_rows],
    }
