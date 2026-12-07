"""Navigation menus and nested items."""

from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class NavigationMenu(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "navigation_menus"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    location: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    # header | footer | mobile | legal
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    items: Mapped[list["NavigationItem"]] = relationship(
        "NavigationItem",
        back_populates="menu",
        cascade="all, delete-orphan",
        order_by="NavigationItem.display_order",
        lazy="selectin",
    )


class NavigationItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "navigation_items"
    __table_args__ = (
        UniqueConstraint("menu_id", "display_order", "parent_id", name="uq_nav_item_order"),
    )

    menu_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("navigation_menus.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("navigation_items.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    label: Mapped[str] = mapped_column(String(150), nullable=False)
    href: Mapped[str] = mapped_column(String(1024), nullable=False)
    link_type: Mapped[str] = mapped_column(String(32), default="internal", nullable=False)
    # internal | external (page_id kept for legacy rows; pages CMS removed)
    page_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    open_in_new_tab: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    icon: Mapped[str | None] = mapped_column(String(64), nullable=True)

    menu: Mapped[NavigationMenu] = relationship("NavigationMenu", back_populates="items")
    children: Mapped[list["NavigationItem"]] = relationship(
        "NavigationItem",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
