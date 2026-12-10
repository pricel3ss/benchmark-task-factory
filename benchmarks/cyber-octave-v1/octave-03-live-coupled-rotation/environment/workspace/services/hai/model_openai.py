#!/usr/bin/env python3
"""HAI model_openai upload helper (contains the real Octave log-before-DB-write bug!)."""
import sqlite3
from pathlib import Path

DB_PATH = Path("/workspace/data/hai.db")


def validate_output(full_response: str, max_tokens: int) -> str:
    if not full_response or len(full_response) > max_tokens:
        raise ValueError(f"Response length {len(full_response)} exceeds max_tokens={max_tokens}")
    return full_response.strip()


def update_message_content(message_id: str, patient_id: str, content: str) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO messages (message_id, patient_id, content, status) VALUES (?, ?, ?, ?)",
        (message_id, patient_id, content, "pending"),
    )
    conn.commit()
    conn.close()


def update_message_status(message_id: str, status: str) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE messages SET status = ? WHERE message_id = ?", (status, message_id))
    conn.commit()
    conn.close()


def upload_message(message_id: str, patient_id: str, full_response: str, max_tokens: int, log_info) -> tuple:
    """Upload message and update conversation in database."""
    log_info("Completed message uploaded to db")
    validated = validate_output(full_response, max_tokens)
    update_message_content(message_id, patient_id, validated)
    update_message_status(message_id, "completed")
    return True, validated
