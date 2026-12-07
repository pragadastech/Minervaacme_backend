"""Public contact form endpoint."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, EmailStr, Field

from app.core.deps import DbSession, client_ip
from app.core.rate_limit import rate_limit
from app.models.content import ContactSubmission
from app.schemas.common import MessageResponse

router = APIRouter(tags=["public-contact"])


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)
    subject: str | None = Field(default=None, max_length=255)
    message: str = Field(min_length=1, max_length=5000)


@router.post("/contact", response_model=MessageResponse)
async def submit_contact(payload: ContactIn, request: Request, db: DbSession):
    await rate_limit(request, limit=10, window=60)
    submission = ContactSubmission(
        name=payload.name,
        email=payload.email.lower(),
        phone=payload.phone,
        subject=payload.subject,
        message=payload.message,
        status="new",
        ip_address=client_ip(request),
        meta={},
    )
    db.add(submission)
    await db.flush()
    return MessageResponse(message="Thank you. We received your message.")
