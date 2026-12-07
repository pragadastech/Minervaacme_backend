"""Website settings schemas."""

from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class WebsiteSettingsUpdate(BaseModel):
    site_title: str | None = None
    tagline: str | None = None
    logo_url: str | None = None
    logo_dark_url: str | None = None
    favicon_url: str | None = None
    theme: dict | None = None
    header_config: dict | None = None
    footer_config: dict | None = None
    social_links: dict | None = None
    contact_info: dict | None = None
    announcement_bar: dict | None = None
    custom_scripts: dict | None = None
    default_seo: dict | None = None
    landing_config: dict | None = None
    maintenance_mode: bool | None = None


class WebsiteSettingsOut(ORMModel):
    id: UUID
    site_title: str
    tagline: str | None
    logo_url: str | None
    logo_dark_url: str | None
    favicon_url: str | None
    theme: dict
    header_config: dict
    footer_config: dict
    social_links: dict
    contact_info: dict
    announcement_bar: dict | None
    custom_scripts: dict = Field(default_factory=dict)
    default_seo: dict
    landing_config: dict = Field(default_factory=dict)
    maintenance_mode: bool


class PublicWebsiteOut(BaseModel):
    site_title: str
    tagline: str | None
    logo_url: str | None
    logo_dark_url: str | None
    favicon_url: str | None
    theme: dict
    header_config: dict
    footer_config: dict
    social_links: dict
    contact_info: dict
    announcement_bar: dict | None
    default_seo: dict
    landing_config: dict = Field(default_factory=dict)
    maintenance_mode: bool
