"""Aggregate API v1 routers."""

from fastapi import APIRouter

from app.api.v1 import auth
from app.api.v1.admin import dashboard, landing, media, people, products, settings
from app.api.v1.admin import content_contacts
from app.api.v1.public import contact, content, website

api_router = APIRouter()

# Auth
api_router.include_router(auth.router)

# Public
public_router = APIRouter(prefix="/public")
public_router.include_router(website.router)
public_router.include_router(content.router)
public_router.include_router(contact.router)
api_router.include_router(public_router)

# Admin
admin_router = APIRouter(prefix="/admin")
admin_router.include_router(dashboard.router)
admin_router.include_router(settings.router)
admin_router.include_router(landing.router)
admin_router.include_router(products.router)
admin_router.include_router(people.router)
admin_router.include_router(media.router)
admin_router.include_router(content_contacts.router)
api_router.include_router(admin_router)
