"""
database.py - SQLite database layer for LCMS
Table: leaving_certificates
"""

import sqlite3
import os
from datetime import datetime

# ── Single source of truth for the database file path ────────────────────────
# Always resolves to the same directory as this file (C:\LCMS\lcms.db),
# regardless of which directory Python is launched from.
import sys

# ── App base directory ────────────────────────────────────────────────────────
# Works correctly both as a Python script AND as a PyInstaller .exe
if getattr(sys, 'frozen', False):
    _APP_DIR = os.path.dirname(sys.executable)  # next to the .exe
else:
    _APP_DIR = os.path.abspath(os.path.dirname(__file__))

DB_PATH = os.path.join(_APP_DIR, "lcms.db")


# ── Connection helper ─────────────────────────────────────────────────────────

def _get_connection() -> sqlite3.Connection:
    """Return a connection with Row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ── DDL ───────────────────────────────────────────────────────────────────────

def create_table() -> None:
    """Create the leaving_certificates table if it does not already exist."""
    # Print the resolved path so it is visible in the terminal on every startup
    print(f"[DB] Using database: {DB_PATH}")

    # Remove read-only attribute if set (can happen after extracting from zip on Windows)
    try:
        if os.path.exists(DB_PATH):
            import stat
            current = os.stat(DB_PATH).st_mode
            os.chmod(DB_PATH, current | stat.S_IWRITE | stat.S_IWGRP | stat.S_IWOTH)
    except Exception:
        pass

    # Also use attrib command on Windows to forcibly clear read-only
    try:
        import subprocess
        subprocess.call(
            ["attrib", "-R", DB_PATH],
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception:
        pass
    conn = _get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS leaving_certificates (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                lc_number      TEXT    UNIQUE NOT NULL,
                full_name      TEXT    NOT NULL,
                father_name    TEXT    NOT NULL DEFAULT '',
                mother_name    TEXT    NOT NULL DEFAULT '',
                dob            TEXT    NOT NULL DEFAULT '',
                dob_words      TEXT    NOT NULL DEFAULT '',
                nationality    TEXT    NOT NULL DEFAULT 'INDIAN',
                mother_tongue  TEXT    NOT NULL DEFAULT '',
                religion       TEXT    NOT NULL DEFAULT '',
                caste          TEXT    NOT NULL DEFAULT '',
                sub_caste      TEXT    NOT NULL DEFAULT '',
                place_of_birth TEXT    NOT NULL DEFAULT '',
                taluka         TEXT    NOT NULL DEFAULT '',
                district       TEXT    NOT NULL DEFAULT '',
                state          TEXT    NOT NULL DEFAULT '',
                admission_date TEXT    NOT NULL DEFAULT '',
                leaving_date   TEXT    NOT NULL DEFAULT '',
                last_class     TEXT    NOT NULL DEFAULT '',
                last_school    TEXT    NOT NULL DEFAULT '',
                progress       TEXT    NOT NULL DEFAULT '',
                gender         TEXT    NOT NULL DEFAULT '',
                class_since    TEXT    NOT NULL DEFAULT '',
                class_since_2  TEXT    NOT NULL DEFAULT '',
                reason_leaving TEXT    NOT NULL DEFAULT '',
                remarks        TEXT    NOT NULL DEFAULT '',
                gen_reg        TEXT    NOT NULL DEFAULT '',
                pen_no         TEXT    NOT NULL DEFAULT '',
                student_id_no  TEXT    NOT NULL DEFAULT '',
                uid_no         TEXT    NOT NULL DEFAULT '',
                school_name    TEXT    NOT NULL DEFAULT '',
                school_org     TEXT    NOT NULL DEFAULT '',
                school_addr    TEXT    NOT NULL DEFAULT '',
                school_mob     TEXT    NOT NULL DEFAULT '',
                school_email   TEXT    NOT NULL DEFAULT '',
                school_rg      TEXT    NOT NULL DEFAULT '',
                school_medium  TEXT    NOT NULL DEFAULT '',
                school_index   TEXT    NOT NULL DEFAULT '',
                school_udise   TEXT    NOT NULL DEFAULT '',
                school_board   TEXT    NOT NULL DEFAULT '',
                created_at     TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)
        conn.commit()
        print("[DB] Table 'leaving_certificates' ready.")

        # ── Migrations: add new columns to existing databases ─────────────────
        existing_cols = {row[1] for row in conn.execute("PRAGMA table_info(leaving_certificates)")}
        migrations = [
            ("class_since_2", "ALTER TABLE leaving_certificates ADD COLUMN class_since_2 TEXT NOT NULL DEFAULT ''"),
        ]
        for col, sql in migrations:
            if col not in existing_cols:
                conn.execute(sql)
                conn.commit()
                print(f"[DB] Migration applied: added column '{col}'.")
    finally:
        conn.close()


# ── LC Number generator ───────────────────────────────────────────────────────

def generate_lc_number(year: int | None = None) -> str:
    """
    Generate the next unique LC number for the given year.

    Format : LC-YYYY-XXXX
    Example: LC-2026-0001

    Strategy
    --------
    1. Query the highest sequence number already used for `year` in the
       leaving_certificates table.
    2. Increment by 1.
    3. Verify the candidate does not already exist (guards against any
       race condition or manual entry that skipped the generator).
    4. Return the first available candidate.

    Parameters
    ----------
    year : int | None
        The 4-digit year to use. Defaults to the current calendar year.

    Returns
    -------
    str
        A unique LC number, e.g. ``"LC-2026-0042"``.
    """
    if year is None:
        year = datetime.now().year

    prefix = f"LC-{year}-"

    conn = _get_connection()
    try:
        # Find the highest sequence already stored for this year.
        # lc_number format is LC-YYYY-XXXX so we can sort lexicographically.
        row = conn.execute(
            """
            SELECT lc_number
            FROM   leaving_certificates
            WHERE  lc_number LIKE ?
            ORDER  BY lc_number DESC
            LIMIT  1
            """,
            (f"{prefix}%",),
        ).fetchone()

        if row:
            # Extract the numeric part after the last '-'
            last_seq = int(row["lc_number"].rsplit("-", 1)[-1])
        else:
            last_seq = 0

        # Find the next available number (skip any manually entered gaps)
        next_seq = last_seq + 1
        while True:
            candidate = f"{prefix}{next_seq:04d}"
            exists = conn.execute(
                "SELECT 1 FROM leaving_certificates WHERE lc_number = ?",
                (candidate,),
            ).fetchone()
            if not exists:
                return candidate
            next_seq += 1

    finally:
        conn.close()


# ── DML ───────────────────────────────────────────────────────────────────────

def insert_record(data: dict) -> tuple[bool, str]:
    """
    Insert or update a leaving certificate record (upsert).

    If the lc_number already exists the record is updated in place.
    This allows the form to be used for both creating and editing.

    Parameters
    ----------
    data : dict
        Must contain 'lc_number' and 'full_name'.
        All other fields are optional and fall back to empty string.

    Returns
    -------
    (True, message)   on success
    (False, message)  on failure
    """
    required = ("lc_number", "full_name")
    for field in required:
        if not data.get(field, "").strip():
            return False, f"'{field}' is required."

    fields = [
        "lc_number", "full_name", "father_name", "mother_name",
        "dob", "dob_words", "nationality", "mother_tongue",
        "religion", "caste", "sub_caste",
        "place_of_birth", "taluka", "district", "state",
        "admission_date", "leaving_date", "last_class", "last_school",
        "progress", "gender", "class_since", "class_since_2",
        "reason_leaving", "remarks",
        "gen_reg", "pen_no", "student_id_no", "uid_no",
        "school_name", "school_org", "school_addr", "school_mob",
        "school_email", "school_rg", "school_medium",
        "school_index", "school_udise", "school_board",
    ]

    payload = {f: data.get(f, "").strip() for f in fields}

    # Build SET clause for the UPDATE branch (exclude lc_number itself)
    set_clause = ", ".join(
        f"{f} = :{f}" for f in fields if f != "lc_number"
    )
    placeholders = ", ".join(f":{f}" for f in fields)
    columns      = ", ".join(fields)

    conn = _get_connection()
    try:
        conn.execute(
            f"""
            INSERT INTO leaving_certificates ({columns})
            VALUES ({placeholders})
            ON CONFLICT(lc_number) DO UPDATE SET {set_clause}
            """,
            payload,
        )
        conn.commit()
        # Determine whether it was an insert or update
        changes = conn.execute("SELECT changes()").fetchone()[0]
        action  = "saved" if changes == 1 else "updated"
        return True, f"Record {action} successfully."
    except sqlite3.Error as e:
        return False, f"Database error: {e}"
    finally:
        conn.close()


def search_record(query: str) -> list[sqlite3.Row]:
    """
    Search leaving_certificates by full_name, father_name, or lc_number.

    - Case-insensitive (SQLite LIKE is case-insensitive for ASCII by default;
      we also apply UPPER() for full Unicode safety)
    - Partial match on all three fields
    - Empty query returns all records ordered by full_name

    Parameters
    ----------
    query : str
        Partial or full name / LC number to search for.

    Returns
    -------
    List of sqlite3.Row objects ordered by full_name.
    """
    conn = _get_connection()
    like = f"%{query.upper()}%"
    try:
        rows = conn.execute(
            """
            SELECT * FROM leaving_certificates
            WHERE  UPPER(full_name)   LIKE ?
               OR  UPPER(father_name) LIKE ?
               OR  UPPER(lc_number)   LIKE ?
            ORDER  BY full_name COLLATE NOCASE
            """,
            (like, like, like),
        ).fetchall()
        return rows
    finally:
        conn.close()


def get_by_lc_number(lc_number: str) -> sqlite3.Row | None:
    """
    Fetch a single record by its unique LC number.

    Parameters
    ----------
    lc_number : str
        The unique LC number to look up.

    Returns
    -------
    sqlite3.Row if found, None otherwise.
    """
    conn = _get_connection()
    try:
        return conn.execute(
            "SELECT * FROM leaving_certificates WHERE lc_number = ?",
            (lc_number,),
        ).fetchone()
    finally:
        conn.close()


# ── Convenience alias kept for backward compatibility ─────────────────────────

def initialize_db() -> None:
    """Alias for create_table(). Called by main.py on startup."""
    create_table()
