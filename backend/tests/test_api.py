import json
from datetime import timedelta

from app.core.time import utcnow
from app.integrations.ai.base import AIConfigurationError, AIRateLimitError
from app.services import ai_service
from tests.conftest import auth

PLAN = json.dumps({
    "status": "plan", "title": "Study abroad", "summary": "s",
    "stages": [{"title": "Prepare", "tasks": [
        {"title": "IELTS", "due_date": f"{utcnow().year + 1}-06-01"},
        {"title": "Pick universities", "due_date": None}]}]})
QUESTIONS = json.dumps({"status": "need_info", "questions": ["Which country?"]})


async def test_auth_required(client):
    for method, path in [("GET", "/v1/me"), ("GET", "/v1/tasks"), ("GET", "/v1/plans"),
                         ("GET", "/v1/memories"), ("GET", "/v1/reminders")]:
        assert (await client.request(method, path)).status_code == 401
    ok = await client.post("/v1/auth/telegram", json={"init_data": auth()["X-Telegram-Init-Data"]})
    assert ok.status_code == 200 and ok.json()["telegram_id"] == 1001
    assert (await client.get("/health/ready")).status_code == 200


async def test_validation_does_not_echo_input(client):
    r = await client.post("/v1/tasks", json={"title": "", "secret": "hunter2"}, headers=auth())
    assert r.status_code == 422 and "hunter2" not in r.text
    big = await client.post("/v1/tasks", content=b"x" * 70_000, headers=auth())
    assert big.status_code == 413
    bad = await client.patch("/v1/me", json={"timezone": "Mars/Base"}, headers=auth())
    assert bad.status_code == 422


async def _conversation(client, user=1001, key="education"):
    r = await client.post("/v1/conversations", json={"assistant_key": key}, headers=auth(user))
    assert r.status_code == 200
    return r.json()["id"]


async def test_chat_history_and_language(client, fake_ai):
    cid = await _conversation(client)
    url = f"/v1/conversations/{cid}/messages"
    fake_ai.replies = ["First", "Second"]
    await client.post(url, json={"content": "I want to study abroad"}, headers=auth())
    r = await client.post(url, json={"content": "Men o'qishni xohlayman"}, headers=auth())
    assert r.json()["assistant_message"]["content"] == "Second"
    call = fake_ai.calls[-1]
    assert [t.role for t in call["turns"]] == ["user", "assistant", "user"]
    assert "Education Assistant" in call["system"] and "Uzbek" in call["system"]
    items = (await client.get(url, headers=auth())).json()["items"]
    assert [m["content"] for m in items][1::2] == ["First", "Second"]


async def test_streaming(client, fake_ai):
    cid = await _conversation(client)
    fake_ai.replies = ["streamed answer"]
    r = await client.post(f"/v1/conversations/{cid}/messages/stream",
                          json={"content": "hello"}, headers=auth())
    assert r.text.count("event: delta") == 3 and "event: done" in r.text
    saved = (await client.get(f"/v1/conversations/{cid}/messages", headers=auth())).json()
    assert saved["items"][-1]["content"] == "streamed answer"


async def test_ai_errors(client, fake_ai):
    cid = await _conversation(client)
    url = f"/v1/conversations/{cid}/messages"
    fake_ai.replies = [AIRateLimitError("x")] * 3
    r = await client.post(url, json={"content": "hi"}, headers=auth())
    assert (r.status_code, r.json()["detail"]) == (429, "ai_rate_limited")
    fake_ai.replies = [AIConfigurationError("x")]
    r = await client.post(url, json={"content": "hi"}, headers=auth())
    assert (r.status_code, r.json()["detail"]) == (502, "ai_not_configured")
    assert (await client.get(url, headers=auth())).json()["items"] == []


async def test_planner_flow(client, fake_ai):
    fake_ai.replies = [QUESTIONS, PLAN]
    draft = (await client.post("/v1/plans/drafts", json={"goal": "I want to study abroad"},
                               headers=auth())).json()
    assert draft["status"] == "needs_info"
    url = f"/v1/plans/drafts/{draft['id']}"
    assert (await client.post(f"{url}/confirm", json={}, headers=auth())).status_code == 409
    draft = (await client.post(f"{url}/answers", json={"answer": "Germany"},
                               headers=auth())).json()
    assert draft["status"] == "ready"
    # до подтверждения ничего не сохранено как план
    assert (await client.get("/v1/plans", headers=auth())).json()["items"] == []
    plan_id = (await client.post(f"{url}/confirm", json={}, headers=auth())).json()["plan_id"]
    assert (await client.post(f"{url}/confirm", json={}, headers=auth())).status_code == 409

    plan = (await client.get(f"/v1/plans/{plan_id}", headers=auth())).json()
    tasks = plan["stages"][0]["tasks"]
    assert [t["title"] for t in tasks] == ["IELTS", "Pick universities"] and tasks[0]["due_at"]
    reminders = (await client.get("/v1/reminders", headers=auth())).json()["items"]
    assert [r["kind"] for r in reminders] == ["deadline"]

    done = await client.patch(f"/v1/tasks/{tasks[0]['id']}", json={"status": "done"},
                              headers=auth())
    assert done.json()["status"] == "done"
    assert (await client.get("/v1/reminders", headers=auth())).json()["items"] == []
    assert (await client.get("/v1/plans", headers=auth())).json()["items"][0]["done"] == 1

    # пересборка: выполненное сохраняется, остальное заменяется
    fake_ai.replies = [json.dumps({"status": "plan", "title": "v2", "stages": [
        {"title": "New stage", "tasks": [{"title": "Apply"}]}]})]
    new = (await client.post(f"/v1/plans/{plan_id}/rebuild", json={"instruction": "faster"},
                             headers=auth())).json()
    await client.post(f"/v1/plans/drafts/{new['id']}/confirm", json={}, headers=auth())
    plan = (await client.get(f"/v1/plans/{plan_id}", headers=auth())).json()
    titles = [t["title"] for s in plan["stages"] for t in s["tasks"]]
    assert titles == ["IELTS", "Apply"] and plan["version"] == 2

    assert (await client.delete(f"/v1/plans/{plan_id}", headers=auth())).status_code == 204
    assert (await client.get("/v1/tasks", headers=auth())).json()["items"] == []


async def test_users_cannot_access_each_other(client, fake_ai):
    cid = await _conversation(client)
    task = (await client.post("/v1/tasks", json={"title": "mine"}, headers=auth())).json()
    fake_ai.replies = [PLAN, PLAN]
    draft = (await client.post("/v1/plans/drafts", json={"goal": "goal one"},
                               headers=auth())).json()
    other_draft = (await client.post("/v1/plans/drafts", json={"goal": "goal two"},
                                     headers=auth())).json()
    plan_id = (await client.post(f"/v1/plans/drafts/{draft['id']}/confirm", json={},
                                 headers=auth())).json()["plan_id"]
    await client.patch("/v1/me", json={"memory_consent": True}, headers=auth())
    memory = (await client.post("/v1/memories", json={"key": "k", "value": "v"},
                                headers=auth())).json()
    when = (utcnow() + timedelta(days=1)).isoformat()
    reminder = (await client.post("/v1/reminders", json={"text": "r", "remind_at": when},
                                  headers=auth())).json()

    attacks = [
        ("GET", f"/v1/conversations/{cid}/messages", None),
        ("POST", f"/v1/conversations/{cid}/messages", {"content": "x"}),
        ("POST", f"/v1/conversations/{cid}/messages/stream", {"content": "x"}),
        ("POST", f"/v1/conversations/{cid}/memory-suggestions", None),
        ("DELETE", f"/v1/conversations/{cid}", None),
        ("PATCH", f"/v1/tasks/{task['id']}", {"status": "done"}),
        ("DELETE", f"/v1/tasks/{task['id']}", None),
        ("POST", "/v1/tasks", {"title": "x", "plan_id": plan_id}),
        ("GET", f"/v1/plans/{plan_id}", None),
        ("PATCH", f"/v1/plans/{plan_id}", {"title": "x"}),
        ("DELETE", f"/v1/plans/{plan_id}", None),
        ("POST", f"/v1/plans/{plan_id}/rebuild", {"instruction": "hack"}),
        ("GET", f"/v1/plans/drafts/{other_draft['id']}", None),
        ("POST", f"/v1/plans/drafts/{other_draft['id']}/confirm", {}),
        ("DELETE", f"/v1/plans/drafts/{other_draft['id']}", None),
        ("PATCH", f"/v1/memories/{memory['id']}", {"value": "x"}),
        ("DELETE", f"/v1/memories/{memory['id']}", None),
        ("POST", "/v1/reminders", {"task_id": task["id"], "remind_at": when}),
        ("PATCH", f"/v1/reminders/{reminder['id']}", {"text": "x"}),
        ("DELETE", f"/v1/reminders/{reminder['id']}", None),
    ]
    for method, path, body in attacks:
        r = await client.request(method, path, json=body, headers=auth(2002))
        assert r.status_code == 404, (method, path, r.status_code, r.text)
    for path in ("/v1/tasks", "/v1/plans", "/v1/memories", "/v1/reminders", "/v1/conversations"):
        assert (await client.get(path, headers=auth(2002))).json()["items"] == []


async def test_memory_consent_and_deletion(client, fake_ai):
    body = {"key": "goal", "value": "learn Python", "category": "goal"}
    assert (await client.post("/v1/memories", json=body, headers=auth())).status_code == 403
    await client.patch("/v1/me", json={"memory_consent": True}, headers=auth())
    first = (await client.post("/v1/memories", json=body, headers=auth())).json()
    again = (await client.post("/v1/memories", json={**body, "value": "learn Go"},
                               headers=auth())).json()
    assert first["id"] == again["id"] and again["memory_value"] == "learn Go"
    secret = await client.post("/v1/memories", json={"key": "p", "value": "пароль 123"},
                               headers=auth())
    assert secret.json()["detail"] == "memory_sensitive"

    cid = await _conversation(client)
    url = f"/v1/conversations/{cid}/messages"
    await client.post(url, json={"content": "hi"}, headers=auth())
    assert "learn Go" in fake_ai.calls[-1]["system"]
    fake_ai.replies = [json.dumps({"items": [
        {"key": "city", "value": "Lives in Samarkand", "category": "fact"},
        {"key": "p", "value": "password is x", "category": "fact"}]})]
    suggestions = (await client.post(f"/v1/conversations/{cid}/memory-suggestions",
                                     headers=auth())).json()["items"]
    assert [s["key"] for s in suggestions] == ["city"]
    assert len((await client.get("/v1/memories", headers=auth())).json()["items"]) == 1

    await client.patch("/v1/me", json={"memory_consent": False}, headers=auth())
    await client.post(url, json={"content": "hi"}, headers=auth())
    assert "learn Go" not in fake_ai.calls[-1]["system"]
    export = (await client.get("/v1/me/export", headers=auth())).json()
    assert export["memories"] and export["messages"]
    assert {"plan_stages", "plan_drafts"} <= set(export)
    assert (await client.delete("/v1/me", headers=auth())).status_code == 204
    assert (await client.get("/v1/conversations", headers=auth())).json()["items"] == []


async def test_long_history_is_summarised(client, fake_ai, monkeypatch):
    ai = ai_service.get_ai_service()
    seen: list[str] = []

    async def generate(system, turns, *, json_schema=None):
        fake_ai.calls.append({"system": system, "turns": turns})
        if system.startswith("Summarise"):
            seen.append(turns[0].content)
            return f"SUMMARY-{len(seen)}"
        return "a" * 1400

    monkeypatch.setattr(ai.provider, "generate", generate)
    cid = await _conversation(client)
    url = f"/v1/conversations/{cid}/messages"
    for i in range(30):
        await client.post(url, json={"content": f"question-{i:02d} " + "x" * 1400},
                          headers=auth())
        if i:  # ни один старый вопрос не теряется: он либо в запросе, либо в сводке
            call = [c for c in fake_ai.calls if not c["system"].startswith("Summarise")][-1]
            sent = " ".join(seen + [t.content for t in call["turns"]])
            assert all(f"question-{n:02d}" in sent for n in range(i + 1)), i
    assert len(seen) > 1 and "SUMMARY-1" in seen[1]  # прошлая сводка дошла до модели


async def test_ai_rate_limit(client, fake_ai, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "ai_rate_limit_per_minute", 1)
    cid = await _conversation(client)
    url = f"/v1/conversations/{cid}/messages"
    assert (await client.post(url, json={"content": "1"}, headers=auth())).status_code == 200
    r = await client.post(url, json={"content": "2"}, headers=auth())
    assert r.status_code == 429 and r.headers["retry-after"]
