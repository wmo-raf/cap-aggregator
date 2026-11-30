"""Content for the public /integrations/ page.

The page is code-defined on purpose: the names below are the tile function's
public contract (docs/tile-contract.md), so they ship and change with it.
``render-layers.json`` is the single copy of the geomanager style — the page
renders it for admins to copy and a Vitest spec
(frontend/src/__tests__/geomanagerRecipe.spec.ts) keeps it in step with our own
map style.
"""

from functools import cache
from pathlib import Path

RENDER_LAYERS_PATH = Path(__file__).with_name("render-layers.json")


@cache
def render_layers_json():
    """The geomanager Layers Configuration, verbatim as an admin pastes it."""
    return RENDER_LAYERS_PATH.read_text(encoding="utf-8").strip()


# Legend items for the geomanager Custom Legend. Mirrors the palette in
# frontend/src/lib/severity.ts (the source of truth).
LEGEND = [
    {"value": "Extreme", "color": "#d42d41"},
    {"value": "Severe", "color": "#f08c11"},
    {"value": "Moderate", "color": "#f4cf00"},
    {"value": "Minor", "color": "#399cc7"},
    {"value": "Unknown", "color": "#82a8df"},
]

# Geomanager Map Popup Configuration rows (all of data type String)
POPUP_FIELDS = [
    {"key": "headline", "label": "Headline"},
    {"key": "event", "label": "Event"},
    {"key": "severity", "label": "Severity"},
    {"key": "urgency", "label": "Urgency"},
    {"key": "certainty", "label": "Certainty"},
    {"key": "authority_name", "label": "Issued by"},
    {"key": "expires", "label": "Expires"},
]

QUERY_PARAMS = [
    {
        "name": "status",
        "type": "list",
        "default": "Actual",
        "meaning": "CAP status. Omit it and only real alerts are served; ask for Test or Exercise by name.",
    },
    {
        "name": "t",
        "type": "ISO 8601 instant",
        "default": "now",
        "meaning": (
            "Point in time to resolve “in effect” against. Round it to the minute so URLs share the cache."
        ),
    },
    {
        "name": "country",
        "type": "list of ISO 3166-1 alpha-2",
        "default": "all",
        "meaning": (
            "Country the alert is attributed to (case-insensitive). Today that is the issuing authority's "
            "country: an alert whose polygon crosses a border is not yet attributed to the neighbour."
        ),
    },
    {"name": "severity", "type": "list", "default": "all", "meaning": "Extreme, Severe, Moderate, Minor, Unknown"},
    {"name": "urgency", "type": "list", "default": "all", "meaning": "Immediate, Expected, Future, Past, Unknown"},
    {
        "name": "certainty",
        "type": "list",
        "default": "all",
        "meaning": "Observed, Likely, Possible, Unlikely, Unknown",
    },
    {"name": "msg_type", "type": "list", "default": "all", "meaning": "Alert, Update"},
    {
        "name": "category",
        "type": "list",
        "default": "all",
        "meaning": "CAP category (Met, Geo, …); matches if the alert has any of them.",
    },
    {"name": "event", "type": "text", "default": "", "meaning": "Case-insensitive substring of the event name."},
]

ALERT_PROPERTIES = [
    {
        "names": ["id"],
        "notes": "Resolved-alert id. The same alert can appear in several tiles; dedupe on this.",
    },
    {"names": ["chain"], "notes": "Event-chain id, used in the address of the alert's page (see below)."},
    {"names": ["event", "headline"], "notes": "From the alert's first info block."},
    {
        "names": ["severity", "urgency", "certainty"],
        "notes": "CAP values as sent. Compare case-insensitively.",
    },
    {"names": ["msg_type", "status"], "notes": "CAP values."},
    {"names": ["authority"], "notes": "Issuing authority's slug."},
    {"names": ["authority_name"], "notes": "Issuing authority's display name."},
    {"names": ["countries", "categories"], "notes": "Comma-separated strings."},
    {
        "names": ["effective", "expires", "onset"],
        "notes": "UTC timestamps as text, e.g. 2026-12-03 06:00:00+00. May be absent.",
    },
]

CENTROID_PROPERTIES = [
    "id",
    "chain",
    "event",
    "headline",
    "severity",
    "urgency",
    "certainty",
    "authority_name",
    "expires",
]
