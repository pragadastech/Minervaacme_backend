"""Global website settings (singleton pattern via application logic)."""

from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class WebsiteSettings(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "website_settings"

    site_title: Mapped[str] = mapped_column(String(255), default="Minerva Acme", nullable=False)
    tagline: Mapped[str | None] = mapped_column(String(500), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    logo_dark_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    favicon_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Theme tokens applied as CSS variables on the public site
    theme: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {
            "colors": {
                "background": "#F7F5F2",
                "foreground": "#0B0F14",
                "muted": "#6B7280",
                "accent": "#0D9488",
                "accentForeground": "#FFFFFF",
                "surface": "#FFFFFF",
                "border": "#E5E2DC",
            },
            "typography": {
                "displayFont": "Syne",
                "bodyFont": "DM Sans",
                "baseSize": "16px",
            },
            "spacing": {"sectionY": "6rem", "containerMax": "1200px"},
            "radius": "0.5rem",
            "buttonStyle": "solid",
        },
    )

    header_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {
            "sticky": True,
            "transparentOnHero": True,
            "showCta": False,
            "ctaLabel": "",
            "ctaHref": "#products",
        },
    )
    footer_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {
            "columns": [],
            "copyright": "",
            "showSocial": True,
        },
    )
    social_links: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    contact_info: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {
            "email": "",
            "phone": "",
            "address": "",
        },
    )
    announcement_bar: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    custom_scripts: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {"head": "", "body_end": ""},
    )
    default_seo: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    landing_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: {
            "hero": {
                "eyebrow": "",
                "headline": "",
                "subheadline": "",
                "image_url": "",
                "primary_cta_label": "View products",
                "primary_cta_href": "#products",
                "secondary_cta_label": "Meet the people",
                "secondary_cta_href": "#people",
            },
            "products": {
                "eyebrow": "Products",
                "title": "What we build",
                "subtitle": "",
            },
            "people": {
                "eyebrow": "People",
                "title": "Dedicated to people",
                "subtitle": "",
            },
            "contact": {
                "eyebrow": "",
                "title": "Get in touch",
                "content": "",
            },
            "about": {
                "eyebrow": "About us",
                "title": "Our story",
                "content": "",
                "image_url": "",
            },
            "vision": {
                "eyebrow": "Vision",
                "title": "Our vision",
                "content": "",
            },
            "mission": {
                "eyebrow": "Mission",
                "title": "Our mission",
                "content": "",
            },
        },
    )
    maintenance_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
