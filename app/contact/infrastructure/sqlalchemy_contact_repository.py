from typing import List, Optional

from sqlalchemy.orm import Session

from app.contact.domain.entities import ContactMessage
from app.contact.infrastructure.orm import ContactMessageModel


def _to_entity(row: ContactMessageModel) -> ContactMessage:
    return ContactMessage(
        id=row.id,
        name=row.name,
        email=row.email,
        message=row.message,
        status=row.status,
        created_at=row.created_at,
    )


class SqlAlchemyContactMessageRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, message: ContactMessage) -> ContactMessage:
        row = ContactMessageModel(
            name=message.name,
            email=message.email,
            message=message.message,
            status=message.status,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _to_entity(row)

    def list(self, status: Optional[str] = None) -> List[ContactMessage]:
        query = self._session.query(ContactMessageModel)
        if status is not None:
            query = query.filter(ContactMessageModel.status == status)
        rows = query.order_by(ContactMessageModel.created_at.desc(), ContactMessageModel.id.desc()).all()
        return [_to_entity(row) for row in rows]

    def get(self, message_id: int) -> Optional[ContactMessage]:
        row = self._session.get(ContactMessageModel, message_id)
        return _to_entity(row) if row else None

    def update(self, message: ContactMessage) -> ContactMessage:
        row = self._session.get(ContactMessageModel, message.id)
        row.status = message.status
        self._session.commit()
        self._session.refresh(row)
        return _to_entity(row)

    def delete(self, message_id: int) -> None:
        row = self._session.get(ContactMessageModel, message_id)
        if row is not None:
            self._session.delete(row)
            self._session.commit()
