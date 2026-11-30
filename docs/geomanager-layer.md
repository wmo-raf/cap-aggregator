# Adding the alerts layer to a geomanager site

How to show the aggregator's current alerts as a map layer on a
[geomanager](https://github.com/wmo-raf/geomanager) site such as ClimWeb. It
uses geomanager's existing *XYZ Vector Tile Layer* type; nothing needs
installing. The tiles themselves are described in
[tile-contract.md](tile-contract.md).

Replace `<aggregator-host>` with the aggregator you are connecting to.

## 1. Create the dataset

In the geomanager admin, add a dataset with:

- **Category / Sub category:** whichever fits your site (create one first if
  none exists; a dataset cannot be saved without them).
- **Layer type:** XYZ Vector Tile Layer
- **Multi-temporal:** unticked. The layer shows alerts in effect now; there is
  no time slider.

## 2. Create the layer

On that dataset, create a layer:

- **Base Tile url:** `https://<aggregator-host>/tiles/alerts/{z}/{x}/{y}`
- **Static Query Params** (optional): to show one country's alerts only, add
  key `country`, value the ISO two-letter code, e.g. `ke`. Several countries:
  `ke,ug,tz`. Leave empty for all countries. Only real alerts (`status=Actual`)
  are served unless you ask otherwise, so no status param is needed.
- **Use Render Layers JSON:** ticked.
- **Layers Configuration:** paste the contents of
  [`frontend/geomanager/render-layers.json`](../frontend/geomanager/render-layers.json).
  Paste it unchanged: do not add an `id` to the layers (they stop being
  clickable) and keep the opacities as plain numbers.

## 3. Legend

Add a **Custom Legend** of type *basic* with these items:

| Value | Color |
|---|---|
| Extreme | `#d42d41` |
| Severe | `#f08c11` |
| Moderate | `#f4cf00` |
| Minor | `#399cc7` |
| Unknown | `#82a8df` |

## 4. Popup

Under **Map Popup Configuration** add these fields, all of data type *String*:

| Data Key | Popup Label |
|---|---|
| `headline` | Headline |
| `event` | Event |
| `severity` | Severity |
| `urgency` | Urgency |
| `certainty` | Certainty |
| `authority_name` | Issued by |
| `expires` | Expires |

## What to expect

- **Freshness:** tiles are at most a minute or two old when they load, but the
  map viewer does not reload them by itself. An alert that expires while the
  map is open stays visible until the user pans, zooms or reloads the page.
- **Expires** shows as a raw UTC timestamp (`2026-12-03 06:00:00+00`); the
  popup does not format dates.
- **No link to the full alert** from the popup yet. The alert's page is
  `https://<aggregator-host>/alerts/<chain>/`, where `chain` is a property on
  every feature.
- **Country filter:** an alert belongs to the country of the authority that
  issued it. A neighbouring country's alert that crosses the border does not
  appear under your country's filter.
- **Admin preview shows the popup twice:** geomanager's layer preview opens
  one popup per style layer under the click (fill and outline). They are
  identical; close one.
- **Edits not showing:** geomanager caches its layer list; if a change to the
  layer does not appear in the map viewer, clear the site cache.
