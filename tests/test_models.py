from sqlalchemy import ForeignKeyConstraint

from app.models.project import Project
from app.models.project_membership import ProjectMembership


def test_project_organization_is_recorded_on_membership() -> None:
    assert "tenant_id" not in Project.__table__.c
    assert "tenant_id" in ProjectMembership.__table__.c
    assert any(
        isinstance(constraint, ForeignKeyConstraint)
        and tuple(column.name for column in constraint.columns)
        == ("user_id", "tenant_id")
        for constraint in ProjectMembership.__table__.constraints
    )
