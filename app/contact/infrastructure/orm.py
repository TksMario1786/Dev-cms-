from sqlalchemy import Column, DateTime, Integer, String, Text, func, text

from app.shared.infrastructure.database import Base


class ContactMessageModel(Base):
    __tablename__ = "contact_messages"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    email = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(16), nullable=False, default="pending", server_default=text("'pending'"))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
