from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.contact.domain.entities import ContactMessage

ContactMessageStatus = Literal["pending", "read"]


class ContactMessageCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)

    def to_entity(self) -> ContactMessage:
        return ContactMessage(name=self.name, email=self.email, message=self.message)


class ContactMessageStatusUpdate(BaseModel):
    status: ContactMessageStatus


class ContactMessageResponse(BaseModel):
    id: int
    name: str
    email: str
    message: str
    status: ContactMessageStatus
    created_at: datetime

    @classmethod
    def from_entity(cls, message: ContactMessage) -> "ContactMessageResponse":
        return cls(
            id=message.id,
            name=message.name,
            email=message.email,
            message=message.message,
            status=message.status,
            created_at=message.created_at,
        )
