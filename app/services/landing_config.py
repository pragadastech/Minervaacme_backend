"""Landing page config defaults and merge helpers."""

DEFAULT_LANDING = {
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
        "content": (
            "To build products and communities that help people grow with clarity, "
            "confidence, and care."
        ),
    },
    "mission": {
        "eyebrow": "Mission",
        "title": "Our mission",
        "content": (
            "We create meaningful applications and spaces that strengthen learning, "
            "connection, and purpose."
        ),
    },
}


def merge_landing_config(existing: dict | None) -> dict:
    """Merge stored landing_config with defaults. Always includes vision + mission."""
    current = existing if isinstance(existing, dict) else {}
    merged: dict = {}

    for section, defaults in DEFAULT_LANDING.items():
        raw = current.get(section)
        section_data = raw if isinstance(raw, dict) else {}
        merged[section] = {**defaults, **section_data}

    # Keep any custom sections the admin may have added
    for section, value in current.items():
        if section not in merged and isinstance(value, dict):
            merged[section] = value

    return merged
