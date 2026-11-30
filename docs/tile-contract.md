# Alert tiles — public contract

The resolved-alert vector tiles are consumed by sites we don't control. They
style layers and build popups against the names below, so a rename breaks them
silently.

The consumer-facing copy of this contract, and the recipe for adding the layer
to a geomanager site, is the public `/integrations/` page
(`src/capaggregator/home/integrations/` for its content,
`home/templates/capagg_home/integrations.html` for its layout). **Keep the two
in step:** a property or param added here must be added there.

**Rule: changes are additive only.** New properties, new query params and new
layers are fine. Renaming or removing anything listed here, or changing a
default, is a breaking change.

The implementation is `capagg_alerts_tile()` in
`src/capaggregator/tiles/management/commands/create_alerts_tile_function.py`,
guarded by `src/capaggregator/tests/test_tiles.py`.

## Endpoint

```
GET https://<aggregator-host>/tiles/alerts/{z}/{x}/{y}
```

- Mapbox Vector Tile (`application/x-protobuf`); an empty tile is `204`.
- Public: no authentication, `Access-Control-Allow-Origin: *`.
- Cached for 60 seconds (`Cache-Control: public, max-age=60`), so a tile is at
  most a minute or two behind the alert state.
- Any zoom is served. Geometry is simplified up to zoom 8 and full detail above
  it; clients that can should declare `maxzoom: 14` on the source and overzoom.

## What a tile contains

One feature per alert *as currently resolved* (an Update replaces the alert it
references; a Cancel removes it), restricted to alerts that are in effect at
the requested instant: `effective <= t < expires`, not cancelled.

## Query parameters

All optional. List parameters are comma-separated and match exactly, in CAP
casing (`Severe`, not `severe`).

| Param | Type | Default | Meaning |
|---|---|---|---|
| `status` | list | `Actual` | CAP status. Omit it and only real alerts are served; ask for `Test` or `Exercise` by name. |
| `t` | ISO 8601 instant | now | Point in time to resolve "in effect" against. Round it to the minute so URLs share the cache. |
| `country` | list of ISO 3166-1 alpha-2 | all | Country the alert is attributed to (case-insensitive). Today that is the issuing authority's country — an alert whose polygon crosses a border is not yet attributed to the neighbour. |
| `severity` | list | all | `Extreme`, `Severe`, `Moderate`, `Minor`, `Unknown` |
| `urgency` | list | all | `Immediate`, `Expected`, `Future`, `Past`, `Unknown` |
| `certainty` | list | all | `Observed`, `Likely`, `Possible`, `Unlikely`, `Unknown` |
| `msg_type` | list | all | `Alert`, `Update` |
| `category` | list | all | CAP category (`Met`, `Geo`, …); matches if the alert has any of them |
| `event` | text | — | Case-insensitive substring of the event name |

## Layers and properties

### `alerts` — polygons

| Property | Notes |
|---|---|
| `id` | Resolved-alert id; the same alert can appear in several tiles, dedupe on this |
| `chain` | Event-chain id; the alert's page is `https://<aggregator-host>/alerts/{chain}/` |
| `event`, `headline` | From the alert's first info block |
| `severity`, `urgency`, `certainty` | CAP values as sent — compare case-insensitively |
| `msg_type`, `status` | CAP values |
| `authority` | Issuing authority's slug |
| `authority_name` | Issuing authority's display name |
| `countries`, `categories` | Comma-separated strings |
| `effective`, `expires`, `onset` | UTC timestamps as text, e.g. `2026-12-03 06:00:00+00`; may be absent |

### `alert_centroids` — points

One point per alert, for keeping small alerts visible at low zoom. Properties:
`id`, `chain`, `event`, `headline`, `severity`, `urgency`, `certainty`,
`authority_name`, `expires`.

## Severity colours

Not part of the tiles, but what our own map and the geomanager recipe use
(MeteoAlarm convention): Extreme `#d42d41`, Severe `#f08c11`, Moderate
`#f4cf00`, Minor `#399cc7`, anything else `#82a8df`. The source of truth is
`frontend/src/lib/severity.ts`.
