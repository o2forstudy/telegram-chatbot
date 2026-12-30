from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "chat_history.sqlite3"


@contextmanager
def open_database(path: Path = DB_PATH):
    """Keep the SQLite checkpointer open for the lifetime of the chatbot."""
    from langgraph.checkpoint.sqlite import SqliteSaver

    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)

    with SqliteSaver.from_conn_string(str(path)) as checkpointer:
        yield checkpointer
