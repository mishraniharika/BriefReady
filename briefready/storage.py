"""Versioned, owner-scoped SQL storage. No unsaved drafts are written here."""

import os
import time
import uuid

from fastapi import HTTPException
from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    Integer,
    String,
    create_engine,
    delete,
    event,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Session

from .engine import Draft, analyze


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"
    id = Column(String(36), primary_key=True)
    owner = Column(String(64), nullable=False, index=True)
    updated = Column(Integer, index=True, nullable=False)
    version = Column(Integer, nullable=False)
    title = Column(String(100), nullable=False)
    domain = Column(String(50))
    role = Column(String(50))
    score = Column(Integer)
    approved = Column(Integer)


class Revision(Base):
    __tablename__ = "brief_versions"
    id = Column(String(60), primary_key=True)
    project_id = Column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    created = Column(Integer)
    draft = Column(JSON)
    template_version = Column(String(40))
    unresolved = Column(JSON)
    checklist = Column(JSON)
    confirmed = Column(JSON)


class Source(Base):
    __tablename__ = "sources"
    id = Column(Integer, primary_key=True)
    revision = Column(ForeignKey("brief_versions.id", ondelete="CASCADE"), index=True)
    kind = Column(String(20))
    body = Column(JSON)


class Requirement(Base):
    __tablename__ = "requirements"
    id = Column(Integer, primary_key=True)
    revision = Column(ForeignKey("brief_versions.id", ondelete="CASCADE"), index=True)
    field_key = Column(String(80))
    status = Column(String(16))
    details = Column(JSON)
    evidence = Column(JSON)
    question = Column(JSON)


def db_url():
    url = os.environ.get("DATABASE_URL") or "sqlite:///briefready.db"
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    return url


BROWSER = (
    bool(os.environ.get("VERCEL") and not os.environ.get("DATABASE_URL"))
    or os.environ.get("BRIEF_STORAGE") == "browser"
)


def make_engine(url):
    db = create_engine(url, pool_pre_ping=True)
    if url.startswith("sqlite"):

        @event.listens_for(db, "connect")
        def configure(conn, record):
            conn.execute("PRAGMA foreign_keys=ON")

    return db


db = None if BROWSER else make_engine(db_url())


def prune(session):
    session.execute(
        delete(Project).where(Project.updated < int(time.time()) - 30 * 86400)
    )


def meta(p):
    return {
        k: getattr(p, k)
        for k in (
            "id",
            "updated",
            "version",
            "title",
            "domain",
            "role",
            "score",
            "approved",
        )
    }


def owned(s, pid, owner):
    p = s.get(Project, pid)
    if not p or p.owner != owner or p.updated < int(time.time()) - 30 * 86400:
        raise HTTPException(404, "Brief not found.")
    return p


def listing(owner):
    with Session(db) as s, s.begin():
        prune(s)
        return [
            meta(p)
            for p in s.scalars(
                select(Project)
                .where(Project.owner == owner)
                .order_by(Project.updated.desc())
            )
        ]


def load(owner, pid, v=None):
    with Session(db) as s:
        p = owned(s, pid, owner)
        r = s.get(Revision, f"{pid}:{v or p.version}")
        if not r:
            raise HTTPException(404, "Version not found.")
        return dict(meta=meta(p), draft=r.draft)


def save(owner, d: Draft, pid=None, version=0):
    now = int(time.time())
    result = analyze(d)
    d.approved = result["approved"]
    d.checked = [x for x in result["checklist"] if x in d.checked]
    attrs = dict(
        title=d.title or d.text.strip()[:64],
        domain=d.domain,
        role=d.role,
        score=result["score"],
        approved=int(d.approved),
        updated=now,
    )
    try:
        with Session(db) as s, s.begin():
            prune(s)
            if pid:
                p = owned(s, pid, owner)
                old = Draft.model_validate(s.get(Revision, f"{pid}:{p.version}").draft)
                if old.text != d.text:
                    raise HTTPException(409, "The original request is immutable.")
                if old.changes != d.changes[: len(old.changes)]:
                    raise HTTPException(
                        409, "Change history cannot be overwritten. Save a new copy."
                    )
                result_update = s.execute(
                    update(Project)
                    .where(Project.id == pid, Project.version == version)
                    .values(version=version + 1, **attrs)
                )
                if result_update.rowcount != 1:
                    raise HTTPException(
                        409,
                        "This brief changed in another tab. Reopen it before saving.",
                    )
            else:
                pid = str(uuid.uuid4())
                p = Project(id=pid, owner=owner, version=1, **attrs)
                s.add(p)
            s.flush()
            rid = f"{pid}:{p.version}"
            s.add(
                Revision(
                    id=rid,
                    project_id=pid,
                    created=now,
                    draft=d.model_dump(),
                    template_version=result["version"],
                    unresolved=result["questions"],
                    checklist=result["checklist"],
                    confirmed=[
                        h["key"] for h in result["items"] if h["status"] == "Confirmed"
                    ],
                )
            )
            s.flush()
            s.add(Source(revision=rid, kind="request", body={"text": d.text}))
            for ch in d.changes:
                s.add(Source(revision=rid, kind=ch.kind, body=ch.model_dump()))
            for h in result["items"]:
                s.add(
                    Requirement(
                        revision=rid,
                        field_key=h["key"],
                        status=h["status"],
                        evidence=h.pop("evidence"),
                        question=h.pop("ask"),
                        details=h,
                    )
                )
            return meta(p)
    except IntegrityError as exc:
        raise HTTPException(409, "Save conflict. Reopen the latest version.") from exc


def remove(owner, pid):
    with Session(db) as s, s.begin():
        s.delete(owned(s, pid, owner))
