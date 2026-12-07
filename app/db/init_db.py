"""Database initialization and seed data."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.models.navigation import NavigationItem, NavigationMenu
from app.models.rbac import Permission, Role, RolePermission, UserRole
from app.models.user import User
from app.models.website import WebsiteSettings

PERMISSIONS = [
    ("Manage website settings", "settings.manage", "settings", "manage"),
    ("Manage media", "media.manage", "media", "manage"),
    ("Manage content modules", "content.manage", "content", "manage"),
    ("Manage users", "users.manage", "users", "manage"),
    ("View analytics", "analytics.view", "analytics", "view"),
    ("Manage contacts", "contacts.manage", "contacts", "manage"),
]

ROLES = {
    "super_admin": ("Super Admin", "Full system access"),
    "admin": ("Admin", "Manage content and settings"),
    "content_manager": ("Content Manager", "Manage products, people, and media"),
    "editor": ("Editor", "Edit products and people"),
    "viewer": ("Viewer", "Read-only access"),
}

ROLE_PERMISSION_MAP = {
    "super_admin": [p[1] for p in PERMISSIONS],
    "admin": [p[1] for p in PERMISSIONS],
    "content_manager": [
        "settings.manage",
        "media.manage",
        "content.manage",
        "analytics.view",
        "contacts.manage",
    ],
    "editor": ["media.manage", "content.manage"],
    "viewer": ["analytics.view"],
}


async def seed_rbac(db: AsyncSession) -> dict[str, Role]:
    perm_by_slug: dict[str, Permission] = {}
    for name, slug, resource, action in PERMISSIONS:
        existing = (
            await db.execute(select(Permission).where(Permission.slug == slug))
        ).scalar_one_or_none()
        if existing:
            perm_by_slug[slug] = existing
            continue
        perm = Permission(name=name, slug=slug, resource=resource, action=action, description=name)
        db.add(perm)
        await db.flush()
        perm_by_slug[slug] = perm

    roles: dict[str, Role] = {}
    for slug, (name, description) in ROLES.items():
        existing = (await db.execute(select(Role).where(Role.slug == slug))).scalar_one_or_none()
        if existing:
            roles[slug] = existing
            continue
        role = Role(name=name, slug=slug, description=description)
        db.add(role)
        await db.flush()
        roles[slug] = role

    for role_slug, perm_slugs in ROLE_PERMISSION_MAP.items():
        role = roles[role_slug]
        for perm_slug in perm_slugs:
            perm = perm_by_slug.get(perm_slug)
            if not perm:
                continue
            exists = (
                await db.execute(
                    select(RolePermission).where(
                        RolePermission.role_id == role.id,
                        RolePermission.permission_id == perm.id,
                    )
                )
            ).scalar_one_or_none()
            if not exists:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))
    await db.flush()
    return roles


async def seed_superuser(db: AsyncSession, roles: dict[str, Role]) -> User:
    email = settings.first_superuser_email.lower()
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing:
        return existing

    user = User(
        email=email,
        hashed_password=hash_password(settings.first_superuser_password),
        full_name=settings.first_superuser_name,
        is_active=True,
        is_superuser=True,
    )
    db.add(user)
    await db.flush()
    db.add(UserRole(user_id=user.id, role_id=roles["super_admin"].id))
    await db.flush()
    return user


async def seed_website_settings(db: AsyncSession) -> WebsiteSettings:
    existing = (await db.execute(select(WebsiteSettings).limit(1))).scalar_one_or_none()
    if existing:
        if existing.site_title in {None, "", "Nexus", "Site"}:
            existing.site_title = "Minerva Acme"
        if not existing.tagline or "extraordinary" in (existing.tagline or "").lower():
            existing.tagline = "Products and people that define Minerva Acme"
        footer = dict(existing.footer_config or {})
        if "Nexus" in (footer.get("copyright") or ""):
            footer["copyright"] = "© Minerva Acme. All rights reserved."
            existing.footer_config = footer
        seo = dict(existing.default_seo or {})
        if (seo.get("meta_title") or "").startswith("Nexus"):
            seo["meta_title"] = "Minerva Acme"
            seo["meta_description"] = "Discover Minerva Acme products and the people behind them."
            existing.default_seo = seo
        if not existing.landing_config:
            existing.landing_config = {
                "hero": {
                    "eyebrow": "",
                    "headline": existing.site_title or "Minerva Acme",
                    "subheadline": existing.tagline
                    or "Products and people that define Minerva Acme",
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
                    "eyebrow": existing.site_title or "Minerva Acme",
                    "title": "Get in touch",
                    "content": "",
                },
            }
        header = dict(existing.header_config or {})
        if header.get("showCta") or (header.get("ctaLabel") or "").strip().lower() in {
            "our products",
            "get started",
        }:
            header["showCta"] = False
            header["ctaLabel"] = ""
            existing.header_config = header
        await db.flush()
        return existing

    settings_row = WebsiteSettings(
        site_title="Minerva Acme",
        tagline="Products and people that define Minerva Acme",
        theme={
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
        header_config={
            "sticky": True,
            "transparentOnHero": True,
            "showCta": False,
            "ctaLabel": "",
            "ctaHref": "#products",
        },
        footer_config={
            "columns": [],
            "copyright": "© Minerva Acme. All rights reserved.",
            "showSocial": True,
        },
        social_links={},
        contact_info={"email": "hello@minervaacme.com", "phone": "", "address": ""},
        default_seo={
            "meta_title": "Minerva Acme",
            "meta_description": "Discover Minerva Acme products and the people behind them.",
        },
        landing_config={
            "hero": {
                "eyebrow": "",
                "headline": "Minerva Acme",
                "subheadline": "Products and people that define Minerva Acme",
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
                "eyebrow": "Minerva Acme",
                "title": "Get in touch",
                "content": "Have a question about Minerva Acme? Send a message and we’ll get back to you.",
            },
            "about": {
                "eyebrow": "About us",
                "title": "Our story",
                "content": (
                    "Minerva Acme is built around products and people — the applications we create "
                    "and the family that gives them meaning. This space shares who we are and why we build."
                ),
                "image_url": "",
            },
        },
    )
    db.add(settings_row)
    await db.flush()
    return settings_row


async def seed_navigation(db: AsyncSession) -> None:
    existing = (
        await db.execute(select(NavigationMenu).where(NavigationMenu.location == "header"))
    ).scalar_one_or_none()
    if existing:
        return

    header = NavigationMenu(name="Header", location="header", is_active=True)
    footer = NavigationMenu(name="Footer", location="footer", is_active=True)
    db.add_all([header, footer])
    await db.flush()

    items = [
        NavigationItem(menu_id=header.id, label="Home", href="/", link_type="internal", display_order=0),
        NavigationItem(menu_id=header.id, label="About", href="/#about", link_type="internal", display_order=1),
        NavigationItem(menu_id=header.id, label="Products", href="/#products", link_type="internal", display_order=2),
        NavigationItem(menu_id=header.id, label="People", href="/#people", link_type="internal", display_order=3),
        NavigationItem(menu_id=header.id, label="Contact", href="/#contact", link_type="internal", display_order=4),
        NavigationItem(menu_id=footer.id, label="About", href="/#about", link_type="internal", display_order=0),
        NavigationItem(menu_id=footer.id, label="Products", href="/#products", link_type="internal", display_order=1),
        NavigationItem(menu_id=footer.id, label="People", href="/#people", link_type="internal", display_order=2),
    ]
    db.add_all(items)
    await db.flush()


async def ensure_about_navigation(db: AsyncSession) -> None:
    """Point About links at the landing #about section (migrate old /about hrefs)."""
    for location, preferred_order in (("header", 1), ("footer", 0)):
        menu = (
            await db.execute(select(NavigationMenu).where(NavigationMenu.location == location))
        ).scalar_one_or_none()
        if menu is None:
            continue

        # Migrate standalone /about page links to the landing section
        legacy = (
            await db.execute(
                select(NavigationItem).where(
                    NavigationItem.menu_id == menu.id,
                    NavigationItem.href == "/about",
                )
            )
        ).scalars().all()
        for item in legacy:
            item.href = "/#about"
            item.label = item.label or "About"

        existing = (
            await db.execute(
                select(NavigationItem).where(
                    NavigationItem.menu_id == menu.id,
                    NavigationItem.href.in_(("/#about", "/about")),
                )
            )
        ).scalar_one_or_none()
        if existing:
            continue
        taken = {
            row[0]
            for row in (
                await db.execute(
                    select(NavigationItem.display_order).where(
                        NavigationItem.menu_id == menu.id,
                        NavigationItem.parent_id.is_(None),
                    )
                )
            ).all()
        }
        order = preferred_order if preferred_order not in taken else (max(taken) + 1 if taken else 0)
        db.add(
            NavigationItem(
                menu_id=menu.id,
                label="About",
                href="/#about",
                link_type="internal",
                display_order=order,
                is_visible=True,
            )
        )
    await db.flush()


async def ensure_about_landing_config(db: AsyncSession) -> None:
    settings_row = (await db.execute(select(WebsiteSettings).limit(1))).scalar_one_or_none()
    if settings_row is None:
        return
    config = dict(settings_row.landing_config or {})
    if config.get("about"):
        return
    config["about"] = {
        "eyebrow": "About us",
        "title": "Our story",
        "content": (
            "Minerva Acme is built around products and people — the applications we create "
            "and the family that gives them meaning. This space shares who we are and why we build."
        ),
        "image_url": "",
    }
    settings_row.landing_config = config
    await db.flush()


async def init_db(db: AsyncSession) -> None:
    roles = await seed_rbac(db)
    await seed_superuser(db, roles)
    await seed_website_settings(db)
    await seed_navigation(db)
    await ensure_about_navigation(db)
    await ensure_about_landing_config(db)
    await db.commit()
