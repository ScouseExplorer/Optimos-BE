"""add client workspaces

Revision ID: 20261123_0008
Revises: 20261123_0007
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261123_0008"
down_revision: Union[str, Sequence[str], None] = "20261123_0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE subscriptions SET messages_limit = 750 WHERE tier = 'agency'")
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.UniqueConstraint("id", "owner_id"),
    )
    op.create_index("ix_workspaces_id", "workspaces", ["id"])
    op.create_index("ix_workspaces_owner_id", "workspaces", ["owner_id"])
    op.create_index("ix_workspaces_created_at", "workspaces", ["created_at"])
    op.create_table(
        "workspace_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id", "owner_id"], ["workspaces.id", "workspaces.owner_id"]),
        sa.UniqueConstraint("workspace_id", "user_id"),
    )
    for column in ("workspace_id", "owner_id", "user_id"):
        op.create_index(f"ix_workspace_members_{column}", "workspace_members", [column])
    for table in ("user_posts", "experiences", "opinions", "chats", "ai_usage"):
        op.add_column(table, sa.Column("workspace_id", sa.Integer(), nullable=True))
        op.create_foreign_key(f"fk_{table}_workspace_id", table, "workspaces", ["workspace_id"], ["id"])
        op.create_index(f"ix_{table}_workspace_id", table, ["workspace_id"])
    if op.get_bind().dialect.name == "postgresql":
        enable_workspace_rls()


def enable_workspace_rls() -> None:
    op.execute("ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE workspace_members ENABLE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY workspace_member_read ON workspace_members FOR SELECT
        USING (owner_id = NULLIF(current_setting('app.current_user_id', true), '')::integer
            OR user_id = NULLIF(current_setting('app.current_user_id', true), '')::integer)
    """)
    op.execute("""
        CREATE POLICY workspace_member_write ON workspace_members FOR ALL
        USING (owner_id = NULLIF(current_setting('app.current_user_id', true), '')::integer)
        WITH CHECK (owner_id = NULLIF(current_setting('app.current_user_id', true), '')::integer)
    """)
    op.execute("""
        CREATE POLICY workspace_read ON workspaces FOR SELECT
        USING (owner_id = NULLIF(current_setting('app.current_user_id', true), '')::integer
            OR EXISTS (SELECT 1 FROM workspace_members m WHERE m.workspace_id = workspaces.id
                AND m.user_id = NULLIF(current_setting('app.current_user_id', true), '')::integer))
    """)
    op.execute("""
        CREATE POLICY workspace_write ON workspaces FOR ALL
        USING (owner_id = NULLIF(current_setting('app.current_user_id', true), '')::integer)
        WITH CHECK (owner_id = NULLIF(current_setting('app.current_user_id', true), '')::integer)
    """)


def downgrade() -> None:
    for table in ("user_posts", "experiences", "opinions", "chats", "ai_usage"):
        op.drop_index(f"ix_{table}_workspace_id", table_name=table)
        op.drop_constraint(f"fk_{table}_workspace_id", table, type_="foreignkey")
        op.drop_column(table, "workspace_id")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP POLICY workspace_read ON workspaces")
    op.drop_table("workspace_members")
    op.drop_table("workspaces")
    op.execute("UPDATE subscriptions SET messages_limit = 999999 WHERE tier = 'agency'")