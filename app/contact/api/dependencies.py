from fastapi import Depends
from sqlalchemy.orm import Session

from app.contact.application.use_cases import (
    CreateContactMessage,
    DeleteContactMessage,
    ListContactMessages,
    UpdateContactMessageStatus,
)
from app.contact.infrastructure.sqlalchemy_contact_repository import SqlAlchemyContactMessageRepository
from app.shared.infrastructure.database import get_db


def get_contact_message_repository(db: Session = Depends(get_db)) -> SqlAlchemyContactMessageRepository:
    return SqlAlchemyContactMessageRepository(db)


def get_create_contact_message(
    repository: SqlAlchemyContactMessageRepository = Depends(get_contact_message_repository),
) -> CreateContactMessage:
    return CreateContactMessage(repository)


def get_list_contact_messages(
    repository: SqlAlchemyContactMessageRepository = Depends(get_contact_message_repository),
) -> ListContactMessages:
    return ListContactMessages(repository)


def get_update_contact_message_status(
    repository: SqlAlchemyContactMessageRepository = Depends(get_contact_message_repository),
) -> UpdateContactMessageStatus:
    return UpdateContactMessageStatus(repository)


def get_delete_contact_message(
    repository: SqlAlchemyContactMessageRepository = Depends(get_contact_message_repository),
) -> DeleteContactMessage:
    return DeleteContactMessage(repository)
