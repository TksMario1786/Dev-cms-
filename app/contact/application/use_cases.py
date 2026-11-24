from typing import List, Optional

from app.contact.domain.entities import ContactMessage
from app.contact.domain.ports import ContactMessageRepository
from app.shared.domain.errors import NotFoundError

CONTACT_MESSAGE_NOT_FOUND = "Mensaje de contacto no encontrado"


def _get_or_raise(repository: ContactMessageRepository, message_id: int) -> ContactMessage:
    message = repository.get(message_id)
    if message is None:
        raise NotFoundError(CONTACT_MESSAGE_NOT_FOUND)
    return message


class CreateContactMessage:
    def __init__(self, repository: ContactMessageRepository):
        self._repository = repository

    def execute(self, message: ContactMessage) -> ContactMessage:
        return self._repository.add(message)


class ListContactMessages:
    def __init__(self, repository: ContactMessageRepository):
        self._repository = repository

    def execute(self, status: Optional[str] = None) -> List[ContactMessage]:
        return self._repository.list(status)


class UpdateContactMessageStatus:
    def __init__(self, repository: ContactMessageRepository):
        self._repository = repository

    def execute(self, message_id: int, status: str) -> ContactMessage:
        message = _get_or_raise(self._repository, message_id)
        message.status = status
        return self._repository.update(message)


class DeleteContactMessage:
    def __init__(self, repository: ContactMessageRepository):
        self._repository = repository

    def execute(self, message_id: int) -> None:
        _get_or_raise(self._repository, message_id)
        self._repository.delete(message_id)
