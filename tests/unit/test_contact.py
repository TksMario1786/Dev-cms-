import unittest
from unittest import TestCase

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.contact.api.schemas import ContactMessageCreate, ContactMessageStatusUpdate
from app.contact.application.use_cases import (
    CreateContactMessage,
    DeleteContactMessage,
    ListContactMessages,
    UpdateContactMessageStatus,
)
from app.contact.domain.entities import ContactMessage
from app.contact.infrastructure.orm import ContactMessageModel
from app.contact.infrastructure.sqlalchemy_contact_repository import SqlAlchemyContactMessageRepository
from app.shared.domain.errors import NotFoundError
from app.shared.infrastructure.database import Base
from tests.fakes import InMemoryContactMessageRepository


class ContactMessageTests(TestCase):
    def setUp(self):
        self.repository = InMemoryContactMessageRepository()
        self.create = CreateContactMessage(self.repository)

    def test_create_defaults_to_pending(self):
        payload = ContactMessageCreate(name="Miguel", email="miguel@example.com", message="Hola")
        created = self.create.execute(payload.to_entity())
        self.assertEqual((created.id, created.status), (1, "pending"))

    def test_status_schema_accepts_only_pending_or_read(self):
        self.assertEqual(ContactMessageStatusUpdate(status="read").status, "read")
        with self.assertRaises(ValidationError):
            ContactMessageStatusUpdate(status="archived")

    def test_list_filters_and_update_status(self):
        first = self.create.execute(ContactMessage("Uno", "uno@example.com", "Mensaje uno"))
        second = self.create.execute(ContactMessage("Dos", "dos@example.com", "Mensaje dos"))
        UpdateContactMessageStatus(self.repository).execute(first.id, "read")

        self.assertEqual(
            [message.id for message in ListContactMessages(self.repository).execute()],
            [second.id, first.id],
        )
        self.assertEqual(
            [message.id for message in ListContactMessages(self.repository).execute("pending")],
            [second.id],
        )
        self.assertEqual(
            [message.id for message in ListContactMessages(self.repository).execute("read")],
            [first.id],
        )

    def test_update_and_delete_missing_message_raise_not_found(self):
        with self.assertRaises(NotFoundError):
            UpdateContactMessageStatus(self.repository).execute(99, "read")
        with self.assertRaises(NotFoundError):
            DeleteContactMessage(self.repository).execute(99)

    def test_sqlalchemy_repository_persists_and_orders_messages(self):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=engine, tables=[ContactMessageModel.__table__])
        try:
            with Session(engine) as session:
                repository = SqlAlchemyContactMessageRepository(session)
                older = repository.add(ContactMessage("Older", "older@example.com", "First"))
                newer = repository.add(ContactMessage("Newer", "newer@example.com", "Second"))
                repository.update(ContactMessage(
                    id=older.id,
                    name=older.name,
                    email=older.email,
                    message=older.message,
                    status="read",
                ))

                self.assertEqual([item.id for item in repository.list()], [newer.id, older.id])
                self.assertEqual([item.id for item in repository.list("read")], [older.id])
                self.assertEqual(repository.get(older.id).status, "read")
                repository.delete(newer.id)
                self.assertIsNone(repository.get(newer.id))
        finally:
            Base.metadata.drop_all(bind=engine, tables=[ContactMessageModel.__table__])
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
