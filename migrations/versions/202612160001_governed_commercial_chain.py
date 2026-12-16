"""Add governed commercial workflow entities and traceability.

Revision ID: 202612160001
Revises: 202612100001
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "202612160001"
down_revision: Union[str, None] = "202612100001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


project_roles = (
    "main_contractor",
    "subcontractor",
    "consultant",
    "principal_agent",
    "quantity_surveyor",
    "client",
)


def _role_enum(name: str) -> sa.Enum:
    return sa.Enum(
        *project_roles,
        name=name,
        native_enum=False,
        create_constraint=True,
    )


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch:
        batch.add_column(
            sa.Column(
                "original_contract_sum",
                sa.Numeric(14, 2),
                server_default=sa.text("0"),
                nullable=False,
            ),
        )
        batch.add_column(
            sa.Column(
                "retention_percentage",
                sa.Numeric(5, 2),
                server_default=sa.text("0"),
                nullable=False,
            ),
        )
        batch.add_column(
            sa.Column(
                "currency",
                sa.String(length=3),
                server_default=sa.text("'ZAR'"),
                nullable=False,
            ),
        )
        batch.create_check_constraint(
            "ck_projects_original_contract_sum_nonnegative",
            "original_contract_sum >= 0",
        )
        batch.create_check_constraint(
            "ck_projects_retention_percentage_range",
            "retention_percentage >= 0 AND retention_percentage <= 100",
        )
        batch.create_check_constraint(
            "ck_projects_currency_uppercase",
            "currency = upper(currency)",
        )

    with op.batch_alter_table("users") as batch:
        batch.add_column(
            sa.Column("platform_role", sa.String(length=14), nullable=True),
        )
        batch.create_check_constraint(
            "platform_role",
            "platform_role IS NULL OR platform_role IN ('platform_admin')",
        )

    with op.batch_alter_table("project_memberships") as batch:
        batch.drop_constraint("project_role", type_="check")
        batch.create_check_constraint(
            "project_role",
            "role IN ('main_contractor', 'subcontractor', 'consultant', "
            "'principal_agent', 'quantity_surveyor', 'client')",
        )

    with op.batch_alter_table("project_invitations") as batch:
        batch.drop_constraint("invitation_project_role", type_="check")
        batch.create_check_constraint(
            "invitation_project_role",
            "role IN ('main_contractor', 'subcontractor', 'consultant', "
            "'principal_agent', 'quantity_surveyor', 'client')",
        )

    with op.batch_alter_table("documents") as batch:
        batch.add_column(sa.Column("originating_tenant_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_documents_originating_tenant",
            "tenants",
            ["originating_tenant_id"],
            ["id"],
            ondelete="SET NULL",
        )

    with op.batch_alter_table("rfis") as batch:
        batch.create_unique_constraint("uq_rfis_id_project", ["id", "project_id"])

    with op.batch_alter_table("outbox_events") as batch:
        batch.add_column(sa.Column("actor_user_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("actor_role", sa.String(), nullable=True))
        batch.add_column(sa.Column("tenant_id", sa.Uuid(), nullable=True))
        batch.add_column(
            sa.Column(
                "occurred_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
        )
        batch.create_foreign_key(
            "fk_outbox_events_actor_user",
            "users",
            ["actor_user_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_foreign_key(
            "fk_outbox_events_tenant",
            "tenants",
            ["tenant_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "instructions",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("reference_number", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("issued_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("issued_by_role", _role_enum("instruction_issued_by_role"), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("issued", "acknowledged", "closed", name="instruction_status", native_enum=False, create_constraint=True),
            server_default="issued",
            nullable=False,
        ),
        sa.Column("acknowledged_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("linked_rfi_id", sa.Uuid(), nullable=True),
        sa.Column("supporting_document_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["issued_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["acknowledged_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["linked_rfi_id", "project_id"],
            ["rfis.id", "rfis.project_id"],
            name="fk_instructions_rfi_project",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["supporting_document_id", "project_id"],
            ["documents.id", "documents.project_id"],
            name="fk_instructions_document_project",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "reference_number", name="uq_instructions_project_reference"),
        sa.UniqueConstraint("id", "project_id", name="uq_instructions_id_project"),
    )
    op.create_index("ix_instructions_project_status", "instructions", ["project_id", "status"])
    op.create_index("ix_instructions_issued_by", "instructions", ["issued_by_user_id"])
    op.create_index("ix_instructions_acknowledged_by", "instructions", ["acknowledged_by_user_id"])

    op.create_table(
        "payment_applications",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("application_number", sa.String(length=50), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("submitted_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("claimed_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "status",
            sa.Enum("submitted", "under_review", "certified", "rejected", name="payment_application_status", native_enum=False, create_constraint=True),
            server_default="submitted",
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("period_start <= period_end", name="ck_payment_applications_valid_period"),
        sa.CheckConstraint("claimed_amount >= 0", name="ck_payment_applications_claimed_nonnegative"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["submitted_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "application_number", name="uq_payment_applications_project_number"),
        sa.UniqueConstraint("id", "project_id", name="uq_payment_applications_id_project"),
    )
    op.create_index("ix_payment_applications_project_status", "payment_applications", ["project_id", "status"])
    op.create_index("ix_payment_applications_submitted_by", "payment_applications", ["submitted_by_user_id"])

    op.create_table(
        "payment_certificates",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("payment_application_id", sa.Uuid(), nullable=False),
        sa.Column("certificate_number", sa.String(length=50), nullable=False),
        sa.Column("certified_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("retention_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("certified_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("certified_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("issued", "paid_tracked", "disputed", name="payment_certificate_status", native_enum=False, create_constraint=True),
            server_default="issued",
            nullable=False,
        ),
        sa.Column("payment_status_reference", sa.String(length=150), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("certified_amount >= 0", name="ck_payment_certificates_certified_nonnegative"),
        sa.CheckConstraint("retention_amount >= 0 AND retention_amount <= certified_amount", name="ck_payment_certificates_retention_range"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["payment_application_id", "project_id"],
            ["payment_applications.id", "payment_applications.project_id"],
            name="fk_payment_certificates_application_project",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["certified_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "certificate_number", name="uq_payment_certificates_project_number"),
        sa.UniqueConstraint("payment_application_id", name="uq_payment_certificates_application"),
        sa.UniqueConstraint("id", "project_id", name="uq_payment_certificates_id_project"),
    )
    op.create_index("ix_payment_certificates_project_status", "payment_certificates", ["project_id", "status"])
    op.create_index("ix_payment_certificates_certified_by", "payment_certificates", ["certified_by_user_id"])

    op.create_table(
        "variations",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("variation_number", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source_instruction_id", sa.Uuid(), nullable=True),
        sa.Column("source_rfi_id", sa.Uuid(), nullable=True),
        sa.Column("proposed_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("submitted_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum("proposed", "submitted", "under_review", "assessed", "approved", "rejected", "certified", name="variation_status", native_enum=False, create_constraint=True),
            server_default="proposed",
            nullable=False,
        ),
        sa.Column("claimed_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("assessed_amount", sa.Numeric(14, 2), nullable=True),
        sa.Column("certified_amount", sa.Numeric(14, 2), nullable=True),
        sa.Column("qs_assessed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("qs_assessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("supporting_document_id", sa.Uuid(), nullable=True),
        sa.Column("payment_certificate_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.CheckConstraint("claimed_amount >= 0", name="ck_variations_claimed_nonnegative"),
        sa.CheckConstraint("assessed_amount IS NULL OR assessed_amount >= 0", name="ck_variations_assessed_nonnegative"),
        sa.CheckConstraint("certified_amount IS NULL OR certified_amount >= 0", name="ck_variations_certified_nonnegative"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_instruction_id", "project_id"], ["instructions.id", "instructions.project_id"], name="fk_variations_instruction_project", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_rfi_id", "project_id"], ["rfis.id", "rfis.project_id"], name="fk_variations_rfi_project", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["supporting_document_id", "project_id"], ["documents.id", "documents.project_id"], name="fk_variations_document_project", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["proposed_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["submitted_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["qs_assessed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["payment_certificate_id", "project_id"],
            ["payment_certificates.id", "payment_certificates.project_id"],
            name="fk_variations_certificate_project",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "variation_number", name="uq_variations_project_number"),
        sa.UniqueConstraint("id", "project_id", name="uq_variations_id_project"),
    )
    op.create_index("ix_variations_project_status", "variations", ["project_id", "status"])
    op.create_index("ix_variations_proposed_by", "variations", ["proposed_by_user_id"])
    op.create_index("ix_variations_submitted_by", "variations", ["submitted_by_user_id"])

    op.create_table(
        "notifications",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("action_url", sa.String(length=500), nullable=False),
        sa.Column("is_read", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id", "tenant_id"],
            ["users.id", "users.tenant_id"],
            name="fk_notifications_user_tenant",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notifications_user_unread_created", "notifications", ["user_id", "is_read", "created_at"])
    op.create_index("ix_notifications_project_created", "notifications", ["project_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_notifications_project_created", table_name="notifications")
    op.drop_index("ix_notifications_user_unread_created", table_name="notifications")
    op.drop_table("notifications")

    op.drop_index("ix_variations_submitted_by", table_name="variations")
    op.drop_index("ix_variations_proposed_by", table_name="variations")
    op.drop_index("ix_variations_project_status", table_name="variations")
    op.drop_table("variations")
    op.drop_index("ix_payment_certificates_certified_by", table_name="payment_certificates")
    op.drop_index("ix_payment_certificates_project_status", table_name="payment_certificates")
    op.drop_table("payment_certificates")
    op.drop_index("ix_payment_applications_submitted_by", table_name="payment_applications")
    op.drop_index("ix_payment_applications_project_status", table_name="payment_applications")
    op.drop_table("payment_applications")
    op.drop_index("ix_instructions_acknowledged_by", table_name="instructions")
    op.drop_index("ix_instructions_issued_by", table_name="instructions")
    op.drop_index("ix_instructions_project_status", table_name="instructions")
    op.drop_table("instructions")

    with op.batch_alter_table("outbox_events") as batch:
        batch.drop_constraint("fk_outbox_events_tenant", type_="foreignkey")
        batch.drop_constraint("fk_outbox_events_actor_user", type_="foreignkey")
        batch.drop_column("occurred_at")
        batch.drop_column("tenant_id")
        batch.drop_column("actor_role")
        batch.drop_column("actor_user_id")
    with op.batch_alter_table("rfis") as batch:
        batch.drop_constraint("uq_rfis_id_project", type_="unique")
    with op.batch_alter_table("documents") as batch:
        batch.drop_constraint("fk_documents_originating_tenant", type_="foreignkey")
        batch.drop_column("originating_tenant_id")

    with op.batch_alter_table("project_invitations") as batch:
        op.execute(
            "UPDATE project_invitations SET role = 'consultant' "
            "WHERE role IN ('principal_agent', 'quantity_surveyor')",
        )
        batch.drop_constraint("invitation_project_role", type_="check")
        batch.create_check_constraint(
            "invitation_project_role",
            "role IN ('main_contractor', 'subcontractor', 'consultant', 'client')",
        )
    with op.batch_alter_table("project_memberships") as batch:
        op.execute(
            "UPDATE project_memberships SET role = 'consultant' "
            "WHERE role IN ('principal_agent', 'quantity_surveyor')",
        )
        batch.drop_constraint("project_role", type_="check")
        batch.create_check_constraint(
            "project_role",
            "role IN ('main_contractor', 'subcontractor', 'consultant', 'client')",
        )
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("platform_role", type_="check")
        batch.drop_column("platform_role")
    with op.batch_alter_table("projects") as batch:
        batch.drop_constraint("ck_projects_currency_uppercase", type_="check")
        batch.drop_constraint("ck_projects_retention_percentage_range", type_="check")
        batch.drop_constraint("ck_projects_original_contract_sum_nonnegative", type_="check")
        batch.drop_column("currency")
        batch.drop_column("retention_percentage")
        batch.drop_column("original_contract_sum")
