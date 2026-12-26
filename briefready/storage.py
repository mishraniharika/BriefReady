"""Versioned, owner-scoped SQL storage. No unsaved drafts are written here."""

import hashlib
import os
import secrets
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

from .engine import Change, Draft, Message, analyze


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


class ClarificationLink(Base):
    __tablename__ = "clarification_links"
    id = Column(String(36), primary_key=True)
    project_id = Column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version = Column(Integer, nullable=False)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    question_keys = Column(JSON, nullable=False)
    created_at = Column(Integer, nullable=False)
    expires_at = Column(Integer, nullable=False)
    used_at = Column(Integer, nullable=True)
    revoked = Column(Integer, nullable=False, default=0)


class ApprovalRecord(Base):
    __tablename__ = "approval_records"
    id = Column(String(36), primary_key=True)
    project_id = Column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version = Column(Integer, nullable=False)
    actor_label = Column(String(120), nullable=False)
    assurance_level = Column(String(40), nullable=False)
    approved_at = Column(Integer, nullable=False)
    invalidated_at = Column(Integer, nullable=True)
    invalidated_reason = Column(String(200), nullable=True)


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
                if not d.approved:
                    s.execute(
                        update(ApprovalRecord)
                        .where(
                            ApprovalRecord.project_id == pid,
                            ApprovalRecord.invalidated_at.is_(None),
                        )
                        .values(
                            invalidated_at=now,
                            invalidated_reason="Brief modified in new version",
                        )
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


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_clarification_link(
    owner: str, pid: str, question_keys: list[str], expires_in_hours: int = 48
) -> dict:
    now = int(time.time())
    expires_at = now + expires_in_hours * 3600
    raw_token = secrets.token_urlsafe(32)
    t_hash = hash_token(raw_token)
    with Session(db) as s, s.begin():
        p = owned(s, pid, owner)
        r = s.get(Revision, f"{pid}:{p.version}")
        if not r:
            raise HTTPException(404, "Version not found.")
        d = Draft.model_validate(r.draft)
        analysis = analyze(d)
        valid_keys = {q for q in analysis["questions"]}
        selected = [k for k in question_keys if k in valid_keys]
        if not selected:
            raise HTTPException(422, "Select at least one open question.")
        ver = p.version
        link_id = str(uuid.uuid4())
        s.add(
            ClarificationLink(
                id=link_id,
                project_id=pid,
                version=ver,
                token_hash=t_hash,
                question_keys=selected,
                created_at=now,
                expires_at=expires_at,
                revoked=0,
            )
        )
    return {
        "id": link_id,
        "token": raw_token,
        "version": ver,
        "question_keys": selected,
        "created_at": now,
        "expires_at": expires_at,
    }


def _valid_link_or_raise(s: Session, token: str, now: int) -> ClarificationLink:
    if not token or len(token) < 16 or len(token) > 128:
        raise HTTPException(404, "Clarification link not found.")
    t_hash = hash_token(token)
    link = s.scalar(
        select(ClarificationLink).where(ClarificationLink.token_hash == t_hash)
    )
    if not link:
        raise HTTPException(404, "Clarification link not found.")
    if link.revoked:
        raise HTTPException(410, "This clarification link has been revoked.")
    if link.used_at is not None:
        raise HTTPException(410, "This clarification link has already been submitted.")
    if link.expires_at < now:
        raise HTTPException(410, "This clarification link has expired.")
    return link


def get_clarification_link(token: str) -> dict:
    now = int(time.time())
    with Session(db) as s:
        link = _valid_link_or_raise(s, token, now)
        p = s.get(Project, link.project_id)
        r = s.get(Revision, f"{link.project_id}:{link.version}")
        if not p or not r:
            raise HTTPException(404, "Clarification link not found.")
        d = Draft.model_validate(r.draft)
        analysis = analyze(d)
        items_by_key = {i["key"]: i for i in analysis["items"]}
        questions = []
        for k in link.question_keys:
            if k in items_by_key:
                it = items_by_key[k]
                questions.append(
                    {
                        "key": it["key"],
                        "label": it["label"],
                        "ask": it["ask"],
                        "current_value": it["value"],
                    }
                )
        confirmed = [
            {"key": items_by_key[k]["key"], "label": items_by_key[k]["label"], "value": items_by_key[k]["value"]}
            for k in analysis["checklist"]
            if k in items_by_key
        ]
        return {
            "project_title": p.title,
            "domain": p.domain,
            "version": link.version,
            "expires_at": link.expires_at,
            "questions": questions,
            "confirmed_summary": confirmed,
            "ready": analysis["ready"],
        }


def submit_clarification_link(
    token: str, answers: dict[str, str], client_name: str = "Client (via link)"
) -> dict:
    now = int(time.time())
    author = (client_name or "Client (via link)").strip()[:100] or "Client (via link)"
    with Session(db) as s, s.begin():
        link = _valid_link_or_raise(s, token, now)
        res_upd = s.execute(
            update(ClarificationLink)
            .where(
                ClarificationLink.id == link.id,
                ClarificationLink.used_at.is_(None),
            )
            .values(used_at=now)
        )
        if res_upd.rowcount != 1:
            raise HTTPException(410, "This clarification link has already been submitted.")
        p = s.get(Project, link.project_id)
        r = s.get(Revision, f"{link.project_id}:{p.version}")
        if not p or not r:
            raise HTTPException(404, "Brief not found.")
        d = Draft.model_validate(r.draft)
        allowed_keys = set(link.question_keys)
        new_msgs = list(d.messages)
        if not new_msgs:
            new_msgs.append(
                Message(
                    id="request",
                    author="Client",
                    source_type="initial",
                    timestamp=r.created or now,
                    order=0,
                    body=d.text,
                )
            )
        new_changes = list(d.changes)
        submitted_count = 0
        for k, ans in answers.items():
            if k not in allowed_keys:
                raise HTTPException(422, f"Question '{k}' is not part of this link.")
            cleaned = (ans or "").strip()
            if not cleaned:
                continue
            if "\x00" in cleaned or len(cleaned) > 1200:
                raise HTTPException(422, "Answer length is invalid.")
            msg_id = f"link-{link.id[:8]}-{submitted_count + 1}"
            new_msgs.append(
                Message(
                    id=msg_id,
                    author=author,
                    source_type="client_link",
                    timestamp=now,
                    order=len(new_msgs),
                    body=cleaned,
                )
            )
            new_changes.append(
                Change(
                    key=k,
                    kind="client",
                    text=cleaned,
                    source=f"{author} (clarification link)",
                )
            )
            submitted_count += 1
        if submitted_count == 0:
            raise HTTPException(422, "Provide at least one answer.")
        new_draft = Draft.model_validate(
            {
                **d.model_dump(),
                "messages": [m.model_dump() for m in new_msgs],
                "changes": [c.model_dump() for c in new_changes],
                "approved": False,
            }
        )
        owner = p.owner
        pid_val = link.project_id
        ver_val = p.version
    meta_out = save(owner, new_draft, pid_val, ver_val)
    return {"submitted": True, "version": meta_out["version"]}


def record_approval(
    owner: str,
    pid: str,
    version: int,
    actor_label: str = "Reviewer",
    assurance_level: str = "reviewer_session",
) -> dict:
    now = int(time.time())
    with Session(db) as s, s.begin():
        p = owned(s, pid, owner)
        if p.version != version:
            raise HTTPException(409, "Version mismatch. Reopen the latest version.")
        r = s.get(Revision, f"{pid}:{version}")
        if not r:
            raise HTTPException(404, "Version not found.")
        d = Draft.model_validate(r.draft)
        if not analyze(d)["ready"]:
            raise HTTPException(409, "Resolve open decisions first.")
        rec = ApprovalRecord(
            id=str(uuid.uuid4()),
            project_id=pid,
            version=version,
            actor_label=actor_label[:120],
            assurance_level=assurance_level[:40],
            approved_at=now,
        )
        s.add(rec)
    d.approved = True
    meta_out = save(owner, d, pid, version)
    return {"meta": meta_out, "approval": {"version": meta_out["version"], "actor_label": actor_label, "assurance_level": assurance_level, "approved_at": now}}


def list_approvals(owner: str, pid: str) -> list[dict]:
    with Session(db) as s:
        owned(s, pid, owner)
        rows = s.scalars(
            select(ApprovalRecord)
            .where(ApprovalRecord.project_id == pid)
            .order_by(ApprovalRecord.approved_at.desc())
        )
        return [
            {
                "id": r.id,
                "version": r.version,
                "actor_label": r.actor_label,
                "assurance_level": r.assurance_level,
                "approved_at": r.approved_at,
                "invalidated_at": r.invalidated_at,
                "invalidated_reason": r.invalidated_reason,
            }
            for r in rows
        ]


def compare_versions(owner: str, pid: str, v1: int, v2: int) -> dict:
    with Session(db) as s:
        owned(s, pid, owner)
        r1 = s.get(Revision, f"{pid}:{v1}")
        r2 = s.get(Revision, f"{pid}:{v2}")
        if not r1 or not r2:
            raise HTTPException(404, "Version not found.")
        a1 = analyze(Draft.model_validate(r1.draft))
        a2 = analyze(Draft.model_validate(r2.draft))
        m1 = {i["key"]: i for i in a1["items"]}
        m2 = {i["key"]: i for i in a2["items"]}
        all_keys = sorted(set(m1) | set(m2))
        changed = []
        for k in all_keys:
            i1 = m1.get(k)
            i2 = m2.get(k)
            if not i1:
                changed.append({"key": k, "label": i2["label"], "change": "added", "after": i2})
            elif not i2:
                changed.append({"key": k, "label": i1["label"], "change": "removed", "before": i1})
            elif (
                i1["status"] != i2["status"]
                or i1["value"] != i2["value"]
                or i1["conflict"] != i2["conflict"]
                or len(i1.get("evidence", [])) != len(i2.get("evidence", []))
            ):
                changed.append(
                    {
                        "key": k,
                        "label": i2["label"],
                        "change": "modified",
                        "before": {"status": i1["status"], "value": i1["value"], "conflict": i1["conflict"], "evidence_count": len(i1.get("evidence", []))},
                        "after": {"status": i2["status"], "value": i2["value"], "conflict": i2["conflict"], "evidence_count": len(i2.get("evidence", []))},
                    }
                )
        return {
            "v1": v1,
            "v2": v2,
            "score_v1": a1["score"],
            "score_v2": a2["score"],
            "score_delta": a2["score"] - a1["score"],
            "approved_v1": a1["approved"],
            "approved_v2": a2["approved"],
            "changed_requirements": changed,
        }
