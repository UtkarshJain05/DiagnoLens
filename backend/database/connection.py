import os
import sqlite3
import threading

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.getenv("DB_PATH") or os.path.join(DB_DIR, "chat.db")
os.makedirs(os.path.dirname(os.path.abspath(DB_NAME)), exist_ok=True)

_thread_local = threading.local()


def get_connection() -> sqlite3.Connection:
    """Return a fast, thread-local SQLite connection configured with WAL and memory caching."""
    conn = getattr(_thread_local, "conn", None)
    if conn is not None:
        return conn

    conn = sqlite3.connect(DB_NAME, timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -8000")
    conn.execute("PRAGMA mmap_size = 16777216")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    _thread_local.conn = conn
    return conn


def init_db():
    """Initialize SQLite tables, migrations, and performance indexes."""
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            last_context TEXT,
            last_content_type TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute("PRAGMA table_info(sessions)")
    columns = [column[1] for column in c.fetchall()]
    if 'last_context' not in columns:
        c.execute("ALTER TABLE sessions ADD COLUMN last_context TEXT")
    if 'last_content_type' not in columns:
        c.execute("ALTER TABLE sessions ADD COLUMN last_content_type TEXT")

    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            role TEXT,
            content TEXT,
            image TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS memory_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER UNIQUE,
            summary TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS upload_cache (
            id TEXT PRIMARY KEY,
            content_type TEXT NOT NULL,
            context TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS user_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            name TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    c.execute("CREATE INDEX IF NOT EXISTS idx_sessions_created ON sessions(created_at DESC)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_messages_session_created ON messages(session_id, created_at, id)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_memory_summaries_created ON memory_summaries(created_at DESC)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_upload_cache_created ON upload_cache(created_at DESC)")
    conn.commit()
