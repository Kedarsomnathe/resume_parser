"""
Resume Parser – SQLite Database Layer
Stores all parsed resume data in a local SQLite database.
"""

import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "resumes.db")

# All 15 parsed fields
FIELDS = [
    "name", "age", "email", "contact_number", "linkedin_id",
    "date_of_birth", "address", "nationality", "education",
    "skills", "projects", "certifications", "interests",
    "hobbies", "languages_known",
]

# Mapping from the parser dict keys → DB column names
_KEY_TO_COL = {
    "Name": "name",
    "Age": "age",
    "Email": "email",
    "Contact Number": "contact_number",
    "LinkedIn ID": "linkedin_id",
    "Date of Birth": "date_of_birth",
    "Address": "address",
    "Nationality": "nationality",
    "Education": "education",
    "Skills": "skills",
    "Projects": "projects",
    "Certifications": "certifications",
    "Interests": "interests",
    "Hobbies": "hobbies",
    "Languages Known": "languages_known",
}


def _get_conn():
    """Get a new SQLite connection (creates the DB file if needed)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the resumes table if it doesn't exist."""
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            filename        TEXT NOT NULL,
            uploaded_at     TEXT NOT NULL,
            name            TEXT DEFAULT '',
            age             TEXT DEFAULT '',
            email           TEXT DEFAULT '',
            contact_number  TEXT DEFAULT '',
            linkedin_id     TEXT DEFAULT '',
            date_of_birth   TEXT DEFAULT '',
            address         TEXT DEFAULT '',
            nationality     TEXT DEFAULT '',
            education       TEXT DEFAULT '',
            skills          TEXT DEFAULT '',
            projects        TEXT DEFAULT '',
            certifications  TEXT DEFAULT '',
            interests       TEXT DEFAULT '',
            hobbies         TEXT DEFAULT '',
            languages_known TEXT DEFAULT ''
        )
    """)
    conn.commit()
    conn.close()


def save_resume(filename: str, parsed_data: dict) -> int:
    """
    Insert a parsed resume record into the database.
    Returns the new row ID.
    """
    conn = _get_conn()
    cols = ["filename", "uploaded_at"] + FIELDS
    vals = [filename, datetime.now().isoformat()]

    for field in FIELDS:
        # Find the matching parser key
        val = ""
        for key, col in _KEY_TO_COL.items():
            if col == field:
                val = parsed_data.get(key, "")
                break
        vals.append(val)

    placeholders = ", ".join(["?"] * len(cols))
    col_names = ", ".join(cols)

    cursor = conn.execute(
        f"INSERT INTO resumes ({col_names}) VALUES ({placeholders})",
        vals,
    )
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def get_all_resumes() -> list:
    """Return all resume records as a list of dicts, newest first."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM resumes ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_resume(row_id: int) -> dict | None:
    """Return a single resume record by its ID."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM resumes WHERE id = ?", (row_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_resume(row_id: int) -> bool:
    """Delete a resume record by its ID. Returns True if a row was deleted."""
    conn = _get_conn()
    cursor = conn.execute("DELETE FROM resumes WHERE id = ?", (row_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted
