
import sqlite3
import os

DATABASE_PATH = os.path.join(
    os.path.dirname(__file__),
    "briefready.db"
)


def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():

    connection = get_db_connection()
    cursor = connection.cursor()

    # Projects Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_name TEXT NOT NULL,
            client_request TEXT NOT NULL,
            analysis_json TEXT,
            client_token TEXT UNIQUE,
            request_id TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Add request_id to existing databases if missing
    columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(projects)"
        ).fetchall()
    ]

    if "request_id" not in columns:
        cursor.execute(
            "ALTER TABLE projects ADD COLUMN request_id TEXT"
        )

    # Prevent duplicate request IDs
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        idx_projects_request_id
        ON projects(request_id)
        WHERE request_id IS NOT NULL
    """)

    # Client Responses Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS client_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            answers_json TEXT NOT NULL,
            submitted_at TEXT NOT NULL,
            FOREIGN KEY (project_id)
            REFERENCES projects(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS project_briefs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL UNIQUE,
            brief_json TEXT NOT NULL,
            status TEXT DEFAULT 'draft',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
        # Project Previews Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS project_previews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL UNIQUE,
            preview_token TEXT NOT NULL UNIQUE,
            preview_json TEXT NOT NULL,
            approval_status TEXT DEFAULT 'pending',
            client_feedback TEXT,
            created_at TEXT NOT NULL,
            reviewed_at TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        )
    """)
    connection.commit()
    connection.close()


if __name__ == "__main__":
    init_db()
    print("BriefReady database initialized successfully!")
