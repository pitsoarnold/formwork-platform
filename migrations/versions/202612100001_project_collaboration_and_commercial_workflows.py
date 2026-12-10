"""Add team invitations, revision history, and commercial workflow records.

Revision ID: 202612100001
Revises: 70d7896d7969
"""

from datetime import UTC, datetime
from typing import Sequence, Union
from uuid import UUID, uuid4

from alembic import op
import sqlalchemy as sa

revision: str = "202612100001"
down_revision: Union[str, None] = "70d7896d7969"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("rfis") as batch_op:
        batch_op.add_column(sa.Column("response", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "assigned_to_user_id",
                sa.Uuid(),
                nullable=True,
            ),
        )
        batch_op.add_column(
            sa.Column(
                "responded_by_user_id",
                sa.Uuid(),
                nullable=True,
            ),
        )
        batch_op.add_column(
            sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        )
        batch_op.add_column(
            sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        )
        batch_op.create_foreign_key(
            "fk_rfis_assigned_to_user",
            "users",
            ["assigned_to_user_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_rfis_responded_by_user",
            "users",
            ["responded_by_user_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "document_revisions",
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("file_url", sa.String(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "document_id",
            "revision",
            name="uq_document_revisions_document_revision",
        ),
    )
    op.create_index(
        "ix_document_revisions_document_id",
        "document_revisions",
        ["document_id"],
    )

    bind = op.get_bind()
    existing_documents = bind.execute(
        sa.text(
            "SELECT id, revision, title, file_url, created_at FROM documents",
        ),
    ).mappings()
    revision_table = sa.table(
        "document_revisions",
        sa.column("id", sa.Uuid()),
        sa.column("document_id", sa.Uuid()),
        sa.column("revision", sa.Integer()),
        sa.column("title", sa.String()),
        sa.column("file_url", sa.String()),
        sa.column("created_by_user_id", sa.Uuid()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    for row in existing_documents:
        document_id = row["id"]
        if not isinstance(document_id, UUID):
            document_id = UUID(str(document_id))
        created_at = row["created_at"] or datetime.now(UTC)
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        op.bulk_insert(
            revision_table,
            [
                {
                    "id": uuid4(),
                    "document_id": document_id,
                    "revision": row["revision"],
                    "title": row["title"],
                    "file_url": row["file_url"],
                    "created_by_user_id": None,
                    "created_at": created_at,
                },
            ],
        )

    op.create_table(
        "project_invitations",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "main_contractor",
                "subcontractor",
                "consultant",
                "client",
                name="invitation_project_role",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("invited_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["invited_by_user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id",
            "email",
            name="uq_project_invitations_project_email",
        ),
    )
    op.create_index(
        "ix_project_invitations_project_id",
        "project_invitations",
        ["project_id"],
    )
    op.create_index(
        "ix_project_invitations_token_hash",
        "project_invitations",
        ["token_hash"],
        unique=True,
    )

    op.create_table(
        "commercial_records",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column(
            "stage",
            sa.Enum(
                "instruction",
                "variation",
                "payment_application",
                "certificate",
                "payment",
                name="commercial_stage",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "draft",
                "submitted",
                "approved",
                "rejected",
                "issued",
                "paid",
                name="commercial_status",
                native_enum=False,
                create_constraint=True,
            ),
            server_default="draft",
            nullable=False,
        ),
        sa.Column("predecessor_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=True),
        sa.Column("currency", sa.String(length=3), server_default="ZAR", nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("payment_reference", sa.String(length=100), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint(
            "amount IS NULL OR amount > 0",
            name="ck_commercial_records_positive_amount",
        ),
        sa.CheckConstraint(
            "currency = upper(currency)",
            name="ck_commercial_records_uppercase_currency",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["predecessor_id", "project_id"],
            ["commercial_records.id", "commercial_records.project_id"],
            name="fk_commercial_records_predecessor_project",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id",
            "project_id",
            name="uq_commercial_records_id_project",
        ),
    )
    op.create_index(
        "ix_commercial_records_project_created",
        "commercial_records",
        ["project_id", "created_at"],
    )
    op.create_index(
        "ix_commercial_records_predecessor_project",
        "commercial_records",
        ["predecessor_id", "project_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_commercial_records_predecessor_project",
        table_name="commercial_records",
    )
    op.drop_index(
        "ix_commercial_records_project_created",
        table_name="commercial_records",
    )
    op.drop_table("commercial_records")
    op.drop_index(
        "ix_project_invitations_token_hash",
        table_name="project_invitations",
    )
    op.drop_index(
        "ix_project_invitations_project_id",
        table_name="project_invitations",
    )
    op.drop_table("project_invitations")
    op.drop_index(
        "ix_document_revisions_document_id",
        table_name="document_revisions",
    )
    op.drop_table("document_revisions")
    with op.batch_alter_table("rfis") as batch_op:
        batch_op.drop_column("closed_at")
        batch_op.drop_column("responded_at")
        batch_op.drop_column("responded_by_user_id")
        batch_op.drop_column("assigned_to_user_id")
        batch_op.drop_column("response")
