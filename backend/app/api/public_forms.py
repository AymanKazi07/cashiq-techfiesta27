import csv
import threading
from datetime import datetime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from pydantic import BaseModel, EmailStr, field_validator

router = APIRouter(prefix="/api/public", tags=["Public Forms"])

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
_FILE_LOCK = threading.Lock()
_IST = ZoneInfo("Asia/Kolkata")


def ensure_data_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR


def _ist_timestamp() -> str:
    return datetime.now(_IST).strftime("%d %b %Y, %I:%M:%S %p IST")


def _append_csv(csv_filename: str, fieldnames: list[str], record: dict) -> None:
    ensure_data_dir()
    csv_path = DATA_DIR / csv_filename

    with _FILE_LOCK:
        next_id = 1
        file_has_content = csv_path.exists() and csv_path.stat().st_size > 0

        if file_has_content:
            with csv_path.open("r", newline="", encoding="utf-8") as f:
                rows = list(csv.reader(f))

            if rows:
                header = rows[0]
                data_rows = rows[1:]
                # Migrate legacy CSV that lacks "id" as its first column
                if header and header[0] != "id":
                    migrated_rows = []
                    for idx, row in enumerate(data_rows, start=1):
                        migrated_rows.append([str(idx), *row])
                    with csv_path.open("w", newline="", encoding="utf-8") as fw:
                        writer = csv.writer(fw)
                        writer.writerow(fieldnames)
                        writer.writerows(migrated_rows)
                    next_id = len(migrated_rows) + 1
                else:
                    next_id = len(data_rows) + 1
                file_has_content = True

        row_with_id = {"id": next_id, **record}
        with csv_path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_has_content:
                writer.writeheader()
            writer.writerow(row_with_id)


class FeedbackRequest(BaseModel):
    type: Literal["feedback", "error"]
    name: str
    email: EmailStr
    message: str

    @field_validator("name", "message")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


class ContactRequest(BaseModel):
    name: str
    contact_number: str
    email: EmailStr
    inquiry_type: str
    message: str

    @field_validator("name", "contact_number", "inquiry_type", "message")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned


@router.post("/feedback")
def submit_feedback(payload: FeedbackRequest):
    record = {
        "timestamp": _ist_timestamp(),
        "name": payload.name,
        "email": str(payload.email),
        "message": payload.message,
    }
    fieldnames = ["id", "timestamp", "name", "email", "message"]

    if payload.type == "feedback":
        _append_csv("feedback.csv", fieldnames, record)
        return {"status": "ok", "message": "Thank you for your feedback!"}

    _append_csv("error_reports.csv", fieldnames, record)
    return {"status": "ok", "message": "Error report logged! Our team will investigate it shortly."}


@router.post("/contact")
def submit_contact(payload: ContactRequest):
    record = {
        "timestamp": _ist_timestamp(),
        "name": payload.name,
        "contact_number": payload.contact_number,
        "email": str(payload.email),
        "inquiry_type": payload.inquiry_type,
        "message": payload.message,
    }
    fieldnames = ["id", "timestamp", "name", "contact_number", "email", "inquiry_type", "message"]
    _append_csv("contact_inquiries.csv", fieldnames, record)
    return {"status": "ok", "message": "Thank you! Our team will contact you shortly."}
