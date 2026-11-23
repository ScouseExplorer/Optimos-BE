from test_billing_and_credit_enforcement import auth_headers, register_and_login, set_feature_cost


def test_workspace_creation_requires_agency_and_enforces_limit(client):
    _, token = register_and_login(client, "workspaces@example.com", "workspace_owner")
    headers = auth_headers(token)
    assert client.post("/api/workspaces", headers=headers, json={"name": "Client"}).status_code == 403
    assert client.post("/api/subscriptions/upgrade/agency", headers=headers).status_code == 200
    for number in range(5):
        response = client.post("/api/workspaces", headers=headers, json={"name": f"Client {number}"})
        assert response.status_code == 201
    assert client.post("/api/workspaces", headers=headers, json={"name": "Extra"}).status_code == 409
    assert len(client.get("/api/workspaces", headers=headers).json()) == 5
    assert client.post("/api/subscriptions/upgrade/free", headers=headers).status_code == 200
    assert client.get("/api/workspaces", headers=headers).json() == []
    assert client.post("/api/subscriptions/upgrade/agency", headers=headers).status_code == 200
    assert len(client.get("/api/workspaces", headers=headers).json()) == 5


def test_workspace_management_and_team_limit(client):
    _, owner_token = register_and_login(client, "ownerws@example.com", "owner_ws")
    member_one, member_one_token = register_and_login(client, "member1ws@example.com", "member_one_ws")
    member_two, _ = register_and_login(client, "member2ws@example.com", "member_two_ws")
    member_three, member_three_token = register_and_login(client, "member3ws@example.com", "member_three_ws")
    headers = auth_headers(owner_token)
    client.post("/api/subscriptions/upgrade/agency", headers=headers)
    first = client.post("/api/workspaces", headers=headers, json={"name": "First"}).json()
    second = client.post("/api/workspaces", headers=headers, json={"name": "Second"}).json()

    assert client.patch(f"/api/workspaces/{first['id']}", headers=headers, json={"name": "Renamed"}).json()["name"] == "Renamed"
    assert client.post(f"/api/workspaces/{first['id']}/users", headers=headers, json={"user_id": member_one["id"]}).status_code == 201
    assert client.post(f"/api/workspaces/{second['id']}/users", headers=headers, json={"user_id": member_one["id"]}).status_code == 201
    assert client.post(f"/api/workspaces/{second['id']}/users", headers=headers, json={"user_id": member_two["id"]}).status_code == 201
    assert client.post(f"/api/workspaces/{first['id']}/users", headers=headers, json={"user_id": member_three["id"]}).status_code == 409
    assert len(client.get("/api/workspaces", headers=auth_headers(member_one_token)).json()) == 2
    assert client.get("/api/workspaces", headers=auth_headers(member_three_token)).json() == []
    assert client.patch(f"/api/workspaces/{first['id']}", headers=auth_headers(member_one_token), json={"name": "No"}).status_code == 403
    assert len(client.get(f"/api/workspaces/{first['id']}/users", headers=headers).json()) == 1
    assert client.delete(f"/api/workspaces/{first['id']}/users/{member_one['id']}", headers=headers).status_code == 204
    assert len(client.get("/api/workspaces", headers=auth_headers(member_one_token)).json()) == 1
    assert client.delete(f"/api/workspaces/{first['id']}", headers=headers).status_code == 204
    assert len(client.get("/api/workspaces", headers=auth_headers(member_one_token)).json()) == 1


def test_workspace_content_isolated_for_members_and_other_accounts(client):
    _, owner_token = register_and_login(client, "contentowner@example.com", "content_owner")
    member, member_token = register_and_login(client, "contentmember@example.com", "content_member")
    _, stranger_token = register_and_login(client, "contentstranger@example.com", "content_stranger")
    owner_headers = auth_headers(owner_token)
    client.post("/api/subscriptions/upgrade/agency", headers=owner_headers)
    first = client.post("/api/workspaces", headers=owner_headers, json={"name": "First"}).json()["id"]
    second = client.post("/api/workspaces", headers=owner_headers, json={"name": "Second"}).json()["id"]
    client.post(f"/api/workspaces/{first}/users", headers=owner_headers, json={"user_id": member["id"]})
    first_headers = {**owner_headers, "X-Workspace-ID": str(first)}
    second_headers = {**owner_headers, "X-Workspace-ID": str(second)}
    member_headers = {**auth_headers(member_token), "X-Workspace-ID": str(first)}
    stranger_headers = {**auth_headers(stranger_token), "X-Workspace-ID": str(first)}

    for path, payload in [
        ("/api/posts", {"content": "private client content"}),
        ("/api/experiences", {"title": "Client", "description": "private", "importance": 3}),
        ("/api/opinions", {"topic": "Client", "opinion": "private"}),
    ]:
        created = client.post(path, headers=first_headers, json=payload)
        assert created.status_code == 201
        record_id = created.json()["id"]
        assert client.get(path, headers=member_headers).json()["total"] == 1
        assert client.get(path, headers=second_headers).json()["total"] == 0
        assert client.get(path, headers=owner_headers).json()["total"] == 0
        assert client.get(path, headers=stranger_headers).status_code == 404
        assert client.delete(f"{path}/{record_id}", headers=second_headers).status_code == 404

    assert client.get("/api/posts", headers={**auth_headers(member_token), "X-Workspace-ID": str(second)}).status_code == 404
    client.post("/api/subscriptions/upgrade/free", headers=owner_headers)
    assert client.get("/api/posts", headers=member_headers).status_code == 403


def test_generation_quota_is_shared_across_workspaces(client, db_session_factory, monkeypatch):
    from fastapi import HTTPException
    from app.models.subscription import Subscription
    from app.services.ai.generation_service import GenerationService

    owner, token = register_and_login(client, "quotaowner@example.com", "quota_owner")
    member, member_token = register_and_login(client, "quotamember@example.com", "quota_member")
    headers = auth_headers(token)
    client.post("/api/subscriptions/upgrade/agency", headers=headers)
    first = client.post("/api/workspaces", headers=headers, json={"name": "First"}).json()["id"]
    second = client.post("/api/workspaces", headers=headers, json={"name": "Second"}).json()["id"]
    client.post(f"/api/workspaces/{second}/users", headers=headers, json={"user_id": member["id"]})
    set_feature_cost(db_session_factory, "generate_post", 0)
    with db_session_factory() as db:
        subscription = db.query(Subscription).filter_by(user_id=owner["id"]).one()
        subscription.messages_used = 748
        db.commit()
    first_headers = {**headers, "X-Workspace-ID": str(first), "Idempotency-Key": "same-key"}
    second_headers = {**auth_headers(member_token), "X-Workspace-ID": str(second), "Idempotency-Key": "same-key"}
    payload = {"user_message": "Draft an idea"}

    original_generate = GenerationService.generate
    def fail_generation(_context):
        raise HTTPException(status_code=502, detail="Generation failed")
    monkeypatch.setattr(GenerationService, "generate", staticmethod(fail_generation))
    assert client.post("/api/chats", headers=first_headers, json=payload).status_code == 502
    assert client.get("/api/subscriptions/usage", headers=headers).json()["messages_used"] == 748
    monkeypatch.setattr(GenerationService, "generate", staticmethod(original_generate))

    first_result = client.post("/api/chats", headers=first_headers, json=payload)
    assert first_result.status_code == 200
    assert client.post("/api/chats", headers=first_headers, json=payload).json()["id"] == first_result.json()["id"]
    second_result = client.post("/api/chats", headers=second_headers, json=payload)
    assert second_result.status_code == 200
    assert second_result.json()["id"] != first_result.json()["id"]
    assert client.get("/api/subscriptions/usage", headers=headers).json()["messages_used"] == 750
    assert client.get("/api/subscriptions/usage", headers=second_headers).json()["messages_used"] == 750
    assert client.get("/api/subscriptions/entitlements", headers=second_headers).json()["tier"] == "agency"
    assert client.post("/api/chats", headers={**first_headers, "Idempotency-Key": "extra"}, json=payload).status_code == 429
    assert client.get("/api/chats", headers=first_headers).json()["total"] == 1
    assert client.get("/api/chats", headers=second_headers).json()["total"] == 1


def test_workspace_postgres_rls_for_non_owner_role(client, engine):
    from pathlib import Path
    from uuid import uuid4
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory
    from sqlalchemy import text

    _, owner_token = register_and_login(client, "rlsowner@example.com", "rls_owner")
    member, _ = register_and_login(client, "rlsmember@example.com", "rls_member")
    stranger, _ = register_and_login(client, "rlsstranger@example.com", "rls_stranger")
    headers = auth_headers(owner_token)
    client.post("/api/subscriptions/upgrade/agency", headers=headers)
    first = client.post("/api/workspaces", headers=headers, json={"name": "Visible"}).json()["id"]
    client.post("/api/workspaces", headers=headers, json={"name": "Private"})
    client.post(f"/api/workspaces/{first}/users", headers=headers, json={"user_id": member["id"]})
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    migration = ScriptDirectory.from_config(config).get_revision("20261123_0008").module
    role = "workspace_test_" + uuid4().hex
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Operations.context(MigrationContext.configure(connection)):
                migration.enable_workspace_rls()
            connection.execute(text(f'CREATE ROLE "{role}" NOLOGIN'))
            connection.execute(text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON workspaces, workspace_members TO "{role}"'))
            connection.execute(text(f'SET LOCAL ROLE "{role}"'))
            connection.execute(text("SELECT set_config('app.current_user_id', :user_id, true)"), {"user_id": str(member["id"])})
            assert connection.execute(text("SELECT id FROM workspaces ORDER BY id")).scalars().all() == [first]
            assert connection.execute(text("SELECT workspace_id FROM workspace_members")).scalars().all() == [first]
            assert connection.execute(text("UPDATE workspaces SET name = 'forbidden' RETURNING id")).scalars().all() == []
            connection.execute(text("SELECT set_config('app.current_user_id', :user_id, true)"), {"user_id": str(stranger["id"])})
            assert connection.execute(text("SELECT id FROM workspaces")).scalars().all() == []
        finally:
            transaction.rollback()


def test_agency_quota_reservation_is_atomic(client, db_session_factory):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi import HTTPException
    from app.models.subscription import Subscription
    from app.services.subscription_service import SubscriptionService

    owner, token = register_and_login(client, "quotaatomic@example.com", "quota_atomic")
    client.post("/api/subscriptions/upgrade/agency", headers=auth_headers(token))
    with db_session_factory() as db:
        subscription = db.query(Subscription).filter_by(user_id=owner["id"]).one()
        subscription.messages_used = 749
        db.commit()
    barrier = Barrier(2)

    def reserve():
        with db_session_factory() as db:
            barrier.wait()
            try:
                SubscriptionService.reserve_agency_generation(db, owner["id"])
                return 200
            except HTTPException as exc:
                return exc.status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(lambda _: reserve(), range(2))) == [200, 429]
    with db_session_factory() as db:
        assert db.query(Subscription).filter_by(user_id=owner["id"]).one().messages_used == 750


def test_workspace_context_under_restricted_postgres_role(client, engine):
    from pathlib import Path
    from types import SimpleNamespace
    from uuid import uuid4
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory
    from sqlalchemy import text
    from sqlalchemy.orm import Session
    from app.auth.dependencies import _set_db_security_context
    from app.services.user_post_service import UserPostService
    from app.services.workspace_service import workspace_context

    owner, owner_token = register_and_login(client, "rlscontextowner@example.com", "rls_context_owner")
    member, _ = register_and_login(client, "rlscontextmember@example.com", "rls_context_member")
    headers = auth_headers(owner_token)
    client.post("/api/subscriptions/upgrade/agency", headers=headers)
    workspace_id = client.post("/api/workspaces", headers=headers, json={"name": "Client"}).json()["id"]
    client.post(f"/api/workspaces/{workspace_id}/users", headers=headers, json={"user_id": member["id"]})
    client.post("/api/posts", headers={**headers, "X-Workspace-ID": str(workspace_id)}, json={"content": "Shared"})

    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    scripts = ScriptDirectory.from_config(config)
    role = "workspace_test_" + uuid4().hex
    with engine.connect() as connection:
        try:
            with Operations.context(MigrationContext.configure(connection)):
                scripts.get_revision("20261017_0003").module._create_rls_policies()
                scripts.get_revision("20261123_0008").module.enable_workspace_rls()
            connection.execute(text(f'CREATE ROLE "{role}" NOLOGIN'))
            connection.execute(text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO "{role}"'))
            connection.execute(text(f'GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO "{role}"'))
            connection.commit()
            connection.execute(text(f'SET ROLE "{role}"'))
            connection.commit()
            with Session(bind=connection) as db:
                _set_db_security_context(db, member["id"], False)
                context = workspace_context(workspace_id, SimpleNamespace(id=member["id"]), db)
                assert context == (owner["id"], workspace_id)
                db.commit()
                rows, total = UserPostService.list_for_user(db, owner["id"])
                assert total == 1
                assert rows[0].content == "Shared"
        finally:
            connection.rollback()
            connection.execute(text("RESET ROLE"))
            connection.execute(text("DROP POLICY IF EXISTS workspace_read ON workspaces"))
            connection.execute(text(f'DROP OWNED BY "{role}"'))
            connection.execute(text(f'DROP ROLE "{role}"'))
            connection.commit()