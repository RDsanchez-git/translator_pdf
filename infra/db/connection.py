import os
import sqlite3
from pathlib import Path

# Desacoplamiento estructural mediante variable de entorno con fallback dinámico
APP_ROOT = os.getenv("APP_ROOT")
if APP_ROOT:
    BASE_DIR = Path(APP_ROOT).resolve()
else:
    BASE_DIR = Path(__file__).resolve().parents[2]


def resolve_sqlite_path(db_path: str) -> str:
    """Redirige SOLO /infra/db/*.db cuando SQLITE_STATE_DIR está definido.

    Los SQLite :memory:, las rutas ajenas y el modo sin opt-in conservan
    su destino original. No crea directorios, ni inicia conexiones.
    """
    if db_path == ":memory:":
        return db_path
    p = Path(db_path)
    absolute = p.resolve() if p.is_absolute() else (BASE_DIR / p).resolve()
    state_setting = os.getenv("SQLITE_STATE_DIR")
    if not state_setting:
        return str(absolute)
    source_dir = (BASE_DIR / "infra" / "db").resolve()
    if absolute.parent != source_dir or absolute.suffix.lower() != ".db":
        return str(absolute)
    state_dir = Path(state_setting)
    if not state_dir.is_absolute():
        state_dir = BASE_DIR / state_dir
    return str((state_dir.resolve() / absolute.name))


def get_connection(db_path: str, timeout: int = 15) -> sqlite3.Connection:
    """Abre sólo la base solicitada. La conexión pertenece al hilo que la crea."""
    conn = sqlite3.connect(resolve_sqlite_path(db_path), timeout=timeout)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(f"PRAGMA busy_timeout={timeout * 1000}")
    except sqlite3.Error:
        conn.close()
        raise
    return conn
