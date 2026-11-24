from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ContactMessage:
    name: str
    email: str
    message: str
    status: str = "pending"
    id: Optional[int] = None
    created_at: Optional[datetime] = None
