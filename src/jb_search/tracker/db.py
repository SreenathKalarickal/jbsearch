from __future__ import annotations

import os
from datetime import datetime

from dotenv import load_dotenv
from peewee import (
    CharField,
    DateTimeField,
    Model,
    SqliteDatabase,
)

load_dotenv()

_db = SqliteDatabase(os.getenv("DB_PATH", "jb_search.db"))


class AppliedJobRecord(Model):
    company = CharField()
    role = CharField()
    applied_date = DateTimeField(default=datetime.now)
    portal = CharField()
    job_url = CharField(unique=True)
    status = CharField(default="applied")

    class Meta:
        database = _db
        table_name = "applied_jobs"


def init_db() -> None:
    _db.connect(reuse_if_open=True)
    _db.create_tables([AppliedJobRecord], safe=True)


def save_applied_job(
    company: str,
    role: str,
    portal: str,
    job_url: str,
    status: str = "applied",
) -> AppliedJobRecord:
    init_db()
    record, _ = AppliedJobRecord.get_or_create(
        job_url=job_url,
        defaults={
            "company": company,
            "role": role,
            "portal": portal,
            "status": status,
            "applied_date": datetime.now(),
        },
    )
    return record


def get_all_applied() -> list[AppliedJobRecord]:
    init_db()
    return list(AppliedJobRecord.select().order_by(AppliedJobRecord.applied_date.desc()))


def update_status(job_url: str, status: str) -> None:
    init_db()
    AppliedJobRecord.update(status=status).where(
        AppliedJobRecord.job_url == job_url
    ).execute()
