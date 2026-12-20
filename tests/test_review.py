import json
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from api.index import app
from briefready import storage as st
from briefready.ai import extract_ai
from briefready.engine import DOMAINS, ROLES, Candidate, Change, Draft, analyze

CASES = json.loads(Path(__file__).with_name("cases.json").read_text())


def draft(text=CASES[0][1], domain="Technology", role=0, **kw):
    return Draft(text=text, domain=domain, role=list(ROLES)[role], **kw)


def change(key, value, kind="client"):
    return Change(key=key, kind=kind, text=value, source="Meeting")


def bykey(result, k):
    return next(i for i in result["items"] if i["key"] == k)


@pytest.mark.parametrize("n", range(len(CASES)))
def test_cases(n):
    domain, text, *assertions = CASES[n]
    r = analyze(draft(text, domain, n % 7))
    assert 0 <= r["score"] <= 100
    for i in r["items"]:
        if i["status"] == "Missing":
            assert not i["evidence"]
        else:
            assert i["evidence"]
            for e in i["evidence"]:
                assert e["quote"] == text[e["start"] : e["end"]]
        if i["key"] in r["checklist"]:
            assert i["status"] == "Confirmed" and i["deliver"] and not i["negative"]
        if i["key"] in r["questions"]:
            assert (
                i["ask"] and i["reason"] and i["risk"] == i["impact"] * i["likelihood"]
            )
    if not assertions:
        assert r["checklist"]
    for rule in assertions:
        if "conflict" in rule:
            assert bykey(r, rule["conflict"])["conflict"]
        if "empty" in rule:
            assert not r["checklist"]
        if "only" in rule:
            assert [bykey(r, k)["value"] for k in r["checklist"]] == [rule["only"]]


def test_reference():
    r = analyze(draft())
    assert [bykey(r, k)["value"] for k in r["checklist"]] == [
        "e-commerce website",
        "payment option",
    ]
    assert {i["value"] for i in r["items"] if i["status"] == "Unclear"} == {
        "modern",
        "simple",
        "ASAP",
    }
    assert r["questions"][0] == "deadline"
    assert set(r["questions"]) >= {"gateway", "budget", "owner", "accept", "details"}
    assert r["score"] == round(25 / 3 + 20 / 5)
    assert not r["approved"] and not r["advice"]
    for h in r["items"]:
        if h["status"] == "Missing":
            assert not h["value"]


def test_recompute_and_provenance():
    d = draft()
    a = analyze(d)
    for v in ["ASAP", "soon", "no idea", "2027-02-30"]:
        d.changes.append(change("deadline", v))
        assert analyze(d)["score"] == a["score"]
    d.changes.append(change("deadline", "2027-03-01"))
    b = analyze(d)
    assert b["score"] > a["score"]
    assert bykey(b, "deadline")["evidence"][-1]["source"] == "Client · Meeting"
    assert "deadline" not in b["questions"]
    d.changes.append(change("item_payment", "Card payments", "edit"))
    assert "item_payment" not in analyze(d)["checklist"]
    assert bykey(analyze(d), "item_payment")["origin"] == "User edit"
    d.changes.append(change("item_payment", "Card payments", "verify"))
    assert bykey(analyze(d), "item_payment")["evidence"][0]["quote"] == "payment option"
    assert bykey(analyze(d), "item_payment")["origin"] == "Verified edit"
    d.changes.append(change("item_payment", "", "reset"))
    assert bykey(analyze(d), "item_payment")["value"] == "payment option"


def test_conflict_requires_answer():
    d = draft("Build a website. No login. Add login.")
    for kind in ["edit", "verify"]:
        d.changes.append(change("item_login", "Login included", kind))
        assert "item_login" not in analyze(d)["checklist"]
    d.changes.append(change("item_login", "Login included"))
    assert "item_login" in analyze(d)["checklist"]


@pytest.mark.parametrize("n", range(7))
def test_approval(n):
    d = draft(domain=list(DOMAINS)[n], role=n, approved=True)
    r = analyze(d)
    assert not r["advice"]
    for k in r["questions"]:
        values = {
            "deadline": "2027-01-15",
            "budget": "INR 75000",
            "accept": "Client sign-off after 3 tests pass",
            "performance": "Under 2 seconds",
            "metrics": "Increase conversions by 10%",
            "gateway": "Stripe",
        }
        d.changes.append(change(k, values.get(k, "Client chose option A")))
    r = analyze(d)
    assert r["score"] == 100 and r["ready"] and r["advice"]
    d.approved = False
    assert not analyze(d)["advice"]


def test_more_constraints():
    r = analyze(
        draft(
            "Create a website with 3 pages, Home, About, Contact. Budget $2000 to $4000. We'll provide images."
        )
    )
    assert not any(i["conflict"] for i in r["items"])
    assert "owner" not in r["questions"]
    assert bykey(r, "budget")["value"] == "$2000 to $4000"
    assert bykey(analyze(draft("Budget 50k")), "budget")["status"] == "Unclear"
    assert "accept" in analyze(draft("Done when it looks good."))["questions"]


def test_ai_mismatched_spans_rejected():
    c = Candidate(
        quote="login",
        category="scope",
        start=0,
        end=5,
        status="Confirmed",
        source_id="request",
        rationale="test",
    )
    assert analyze(draft(candidates=[c])) == analyze(draft())
    c.quote = "rocket ship"
    c.start = 17
    c.end = 28
    assert not analyze(draft("Do not include a rocket ship", candidates=[c]))[
        "checklist"
    ]
    c.start = 8
    c.end = 19
    assert analyze(draft("Build a rocket ship", candidates=[c]))["checklist"]


def test_ai_retry_and_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    with patch(
        "briefready.ai.httpx.post", side_effect=httpx.TimeoutException("offline")
    ) as call:
        assert not extract_ai(draft())[0] and call.call_count == 2
    with patch("briefready.ai.httpx.post") as call:
        call.return_value.raise_for_status.side_effect = httpx.HTTPStatusError(
            "provider error",
            request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
            response=httpx.Response(503),
        )
        assert not extract_ai(draft())[0] and call.call_count == 2
    with patch("briefready.ai.httpx.post") as call:
        call.return_value.json.return_value = {
            "choices": [{"message": {"content": "bad"}}]
        }
        assert not extract_ai(draft())[0] and call.call_count == 2


def test_analysis_without_ai_key_uses_local_rules(client, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    d = draft()
    with patch("briefready.ai.httpx.post") as call:
        response = client.post(
            "/api/analyze",
            json={"draft": d.model_dump(), "consent": True},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "AI is unavailable. Used local rules."
    assert body["candidates"] == []
    assert body["result"] == analyze(d)
    call.assert_not_called()


def test_malformed_request_returns_safe_validation_error(client):
    response = client.post("/api/analyze", json={"draft": {}})
    assert response.status_code == 422
    assert response.json() == {
        "detail": "Check the request, role, domain and field lengths."
    }


def test_database_failure_returns_safe_service_error(client, monkeypatch):
    def fail(_):
        raise OperationalError(
            "SELECT 1",
            {},
            Exception("private database connection detail"),
        )

    monkeypatch.setattr(st, "listing", fail)
    with TestClient(
        app,
        headers={"x-brief-session": "a" * 64},
        raise_server_exceptions=False,
    ) as failing:
        response = failing.get("/api/projects")
    assert response.status_code == 503
    assert response.json() == {
        "detail": "Project storage is temporarily unavailable."
    }
    assert "private database connection detail" not in response.text


def test_unicode_evidence_offsets_and_negative_constraints():
    d = draft(
        "🎨 Build a website. No login. No payment gateway.",
        domain="Technology",
    )
    result = analyze(d)
    for item in result["items"]:
        for evidence in item["evidence"]:
            if evidence["source"] == "request":
                assert d.text[evidence["start"] : evidence["end"]] == evidence["quote"]
    assert [bykey(result, key)["value"] for key in result["checklist"]] == ["website"]
    assert not any(
        key in result["checklist"] for key in ("item_login", "item_payment", "gateway")
    )


def test_limits():
    for t in ["    ", "", "x" * 6001]:
        with pytest.raises(ValidationError):
            draft(t)
    assert analyze(draft("x" * 6000))["score"] == 0
    assert len(DOMAINS) == len(ROLES) == 7


def test_role_label_and_legacy_saved_role():
    assert list(ROLES)[-1] == "Client / small business owner"
    legacy = Draft(
        text="Build a project",
        domain="Technology",
        role="Client / business owner",
    )
    assert legacy.role == "Client / small business owner"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        st, "db", st.make_engine("sqlite:///" + str(tmp_path / "test.db"))
    )
    monkeypatch.setattr(st, "BROWSER", False)
    with TestClient(app, headers={"x-brief-session": "a" * 64}) as c:
        yield c
    st.db.dispose()


def test_storage(client):
    d = draft()
    payload = {"draft": d.model_dump()}
    with patch("api.index.extract_ai") as call:
        assert client.post("/api/analyze", json=payload).status_code == 200
        call.assert_not_called()
    assert client.get("/api/projects").json() == []
    r = client.post("/api/projects", json=payload)
    assert r.status_code == 201
    path = "/api/projects/" + r.json()["id"]
    assert client.get(path, headers={"x-brief-session": "b" * 64}).status_code == 404
    assert client.delete(path, headers={"x-brief-session": "b" * 64}).status_code == 404
    assert client.get(path, headers={"x-brief-session": "x"}).status_code == 401
    assert client.post(path + "/review?version=1", json={}).status_code == 409
    assert (
        client.post(
            path + "/versions",
            json={"version": 1, "draft": draft("Changed source").model_dump()},
        ).status_code
        == 409
    )
    answer = {"version": 1, "change": change("deadline", "2027-02-12").model_dump()}
    v2 = client.post(path + "/answers", json=answer)
    assert v2.status_code == 200 and v2.json()["version"] == 2
    assert client.post(path + "/answers", json=answer).status_code == 409
    assert not client.get(path + "?version=1").json()["draft"]["changes"]
    assert client.get(path).json()["draft"]["changes"][0]["text"] == "2027-02-12"
    assert client.delete(path).status_code == 200
    assert client.get(path).status_code == 404
    with st.Session(st.db) as s:
        for model in (st.Project, st.Revision, st.Requirement, st.Source):
            assert not s.scalars(select(model)).all()


def test_retention(client):
    with patch("briefready.storage.time.time", return_value=1):
        m = client.post("/api/projects", json={"draft": draft().model_dump()}).json()
    assert client.get("/api/projects/" + m["id"]).status_code == 404
    assert client.get("/api/projects").json() == []


def test_platform_types_and_overlap():
    r = analyze(
        draft(
            "Build an Android only app. No iOS. Use React. Add an admin dashboard and a sign up form."
        )
    )
    assert not any(h["conflict"] for h in r["items"])
    values = [bykey(r, k)["value"] for k in r["checklist"]]
    assert "dashboard" not in values and "sign up" not in values
    assert "admin dashboard" in values and "sign up form" in values


def test_manual_item():
    d = draft()
    d.changes.append(change("manual_1", "Landing banner", "edit"))
    assert "manual_1" in analyze(d)["questions"]
    d.changes.append(change("manual_1", "Landing banner", "verify"))
    assert "manual_1" in analyze(d)["checklist"]
    d.changes.append(change("manual_1", "", "reset"))
    assert not any(h["key"] == "manual_1" for h in analyze(d)["items"])
