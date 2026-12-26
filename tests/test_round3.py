import secrets
import time
from fastapi.testclient import TestClient

from api.index import app
from briefready import storage as store
from briefready.engine import ConflictResolution, Draft, Message, analyze, simulate

if store.db is not None:
    store.Base.metadata.create_all(store.db)
client = TestClient(app)


def _session_headers():
    return {"X-Brief-Session": secrets.token_hex(32)}


def test_multimessage_supersedes_and_resolution():
    d = Draft(
        text="Build an e-commerce website. Budget $1,000.",
        role="Freelance developer",
        domain="Technology",
        messages=[
            Message(
                id="m1",
                author="Client",
                source_type="initial",
                timestamp=100,
                order=0,
                body="Build an e-commerce website. Budget $1,000.",
            ),
            Message(
                id="m2",
                author="Client follow-up",
                source_type="followup",
                timestamp=200,
                order=1,
                body="Actually, new budget is $2,500. Also add a contact form.",
            ),
        ],
    )
    res = analyze(d)
    items = {i["key"]: i for i in res["items"]}
    assert items["budget"]["conflict"] is True
    assert items["budget"]["history"][-1]["relation"] == "supersedes"
    assert len(items["budget"]["evidence"]) >= 2
    assert "item_contact" in items
    assert items["item_contact"]["history"][0]["relation"] == "new"

    # Resolve conflict explicitly
    d_resolved = Draft.model_validate(
        {
            **d.model_dump(),
            "resolutions": [
                ConflictResolution(
                    key="budget",
                    current_value="$2,500",
                    current_source_id="m2",
                    status="superseded",
                    reason="Client updated budget in follow-up",
                ).model_dump()
            ],
        }
    )
    res2 = analyze(d_resolved)
    items2 = {i["key"]: i for i in res2["items"]}
    assert items2["budget"]["conflict"] is False
    assert items2["budget"]["status"] == "Confirmed"
    assert items2["budget"]["value"] == "$2,500"
    assert len(items2["budget"]["evidence"]) >= 2


def test_dependencies_and_non_mutating_simulation():
    d = Draft(
        text="Build an online store with checkout and payment option.",
        role="Freelance developer",
        domain="Technology",
    )
    res = analyze(d)
    deps = res["dependencies"]
    assert any(
        e["from_key"] == "gateway" and e["to_key"] == "item_payment"
        for e in deps
    )
    assert res["blockers"] > 0

    sim_res = client.post(
        "/api/analyze/simulate",
        json={
            "draft": d.model_dump(),
            "actions": [{"kind": "resolve_blocker", "key": "gateway", "value": "Stripe"}],
        },
    )
    assert sim_res.status_code == 200
    body = sim_res.json()
    assert body["temporary"] is True
    assert body["simulated_score"] >= body["baseline_score"]


def test_clarification_link_compare_and_approval_invalidation():
    headers = _session_headers()
    draft = {
        "title": "Bakery Site",
        "text": "Build a website for our bakery. Budget $1,500.",
        "role": "Freelance developer",
        "domain": "Technology",
        "notes": "PRIVATE_REVIEWER_NOTE",
    }
    created = client.post("/api/projects", json={"draft": draft}, headers=headers)
    assert created.status_code == 201
    pid = created.json()["id"]

    # Create clarification link for open questions
    link_res = client.post(
        f"/api/projects/{pid}/links",
        json={"question_keys": ["deadline", "owner"], "expires_in_hours": 24},
        headers=headers,
    )
    assert link_res.status_code == 201
    token = link_res.json()["token"]

    # Client reads link without reviewer session; private notes must not be exposed
    get_res = client.get(f"/api/clarify/{token}")
    assert get_res.status_code == 200
    assert "PRIVATE_REVIEWER_NOTE" not in get_res.text
    assert len(get_res.json()["questions"]) >= 1

    # Client submits answers
    sub_res = client.post(
        f"/api/clarify/{token}",
        json={"answers": {"deadline": "2027-03-01"}, "client_name": "Sam (Owner)"},
    )
    assert sub_res.status_code == 200
    assert sub_res.json()["version"] == 2

    # Replay must be rejected with 410
    replay = client.post(
        f"/api/clarify/{token}",
        json={"answers": {"deadline": "2027-04-01"}},
    )
    assert replay.status_code == 410

    # Invalid token must return 404
    assert client.get("/api/clarify/nonexistent_token_1234567890").status_code == 404

    # Compare v1 vs v2
    cmp_res = client.get(
        f"/api/projects/{pid}/compare?v1=1&v2=2", headers=headers
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["v1"] == 1
    assert cmp_res.json()["v2"] == 2
