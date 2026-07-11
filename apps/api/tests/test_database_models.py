from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import AuditEvent, Base, Document, Matter, User, Workspace
from app.db.models import ConfidentialityLevel


def test_workspace_relationships_and_matter_metadata() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        owner = User(email="lawyer@example.test", display_name="Test Lawyer")
        workspace = Workspace(name="Employment Team", owner=owner)
        matter = Matter(
            name="Unfair dismissal review",
            workspace=workspace,
            owner=owner,
            jurisdiction="GB-ENG",
            practice_area="employment",
            confidentiality=ConfidentialityLevel.HIGHLY_CONFIDENTIAL,
        )
        document = Document(
            workspace=workspace,
            matter=matter,
            uploaded_by=owner,
            filename="claim.txt",
            content_type="text/plain",
            storage_key="workspaces/test/claim.txt",
            jurisdiction="GB-ENG",
        )
        event = AuditEvent(
            workspace=workspace,
            matter=matter,
            actor=owner,
            event_type="document.created",
            details={"document_id": "pending"},
        )
        session.add_all([document, event])
        session.commit()

        loaded = session.scalar(select(Workspace).where(Workspace.id == workspace.id))
        assert loaded is not None
        assert loaded.owner.email == "lawyer@example.test"
        assert loaded.matters == [matter]
        assert loaded.documents == [document]
        assert matter.jurisdiction == "GB-ENG"
        assert matter.practice_area == "employment"
        assert matter.confidentiality is ConfidentialityLevel.HIGHLY_CONFIDENTIAL
        assert matter.documents == [document]
        assert loaded.audit_events == [event]
