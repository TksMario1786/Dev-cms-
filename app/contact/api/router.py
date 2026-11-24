from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from app.contact.api.dependencies import (
    get_create_contact_message,
    get_delete_contact_message,
    get_list_contact_messages,
    get_update_contact_message_status,
)
from app.contact.api.schemas import (
    ContactMessageCreate,
    ContactMessageResponse,
    ContactMessageStatus,
    ContactMessageStatusUpdate,
)
from app.contact.application.use_cases import (
    CreateContactMessage,
    DeleteContactMessage,
    ListContactMessages,
    UpdateContactMessageStatus,
)
from app.shared.api.security import require_api_key

router = APIRouter(prefix="/api/contact", tags=["Contact"])


@router.post("", response_model=ContactMessageResponse, status_code=status.HTTP_201_CREATED)
def create_contact_message(
    payload: ContactMessageCreate,
    use_case: CreateContactMessage = Depends(get_create_contact_message),
):
    return ContactMessageResponse.from_entity(use_case.execute(payload.to_entity()))


@router.get(
    "",
    response_model=List[ContactMessageResponse],
    dependencies=[Depends(require_api_key)],
)
def list_contact_messages(
    message_status: Optional[ContactMessageStatus] = Query(default=None, alias="status"),
    use_case: ListContactMessages = Depends(get_list_contact_messages),
):
    return [
        ContactMessageResponse.from_entity(message)
        for message in use_case.execute(message_status)
    ]


@router.patch(
    "/{message_id}",
    response_model=ContactMessageResponse,
    dependencies=[Depends(require_api_key)],
)
def update_contact_message_status(
    message_id: int,
    payload: ContactMessageStatusUpdate,
    use_case: UpdateContactMessageStatus = Depends(get_update_contact_message_status),
):
    message = use_case.execute(message_id, payload.status)
    return ContactMessageResponse.from_entity(message)


@router.delete("/{message_id}", dependencies=[Depends(require_api_key)])
def delete_contact_message(
    message_id: int,
    use_case: DeleteContactMessage = Depends(get_delete_contact_message),
):
    use_case.execute(message_id)
    return {"message": f"Mensaje #{message_id} eliminado correctamente"}
