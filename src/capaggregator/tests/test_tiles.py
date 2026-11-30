"""The capagg_alerts_tile() Martin function source must be callable — a
regression guard for the varchar[] vs text[] overlap-operator bug that made
every tile request a 500 — and must keep the public contract external map
sites build against (docs/tile-contract.md)."""

from datetime import timedelta

from django.contrib.gis.geos import MultiPolygon, Point, Polygon
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.utils import timezone

from capaggregator.tests.factories import create_event_chain, create_source_authority


def _tile(query_params="{}"):
    with connection.cursor() as cursor:
        cursor.execute("SELECT capagg_alerts_tile(0, 0, 0, %s::json)", [query_params])
        return bytes(cursor.fetchone()[0])


def _active_chain(authority=None, **resolved_kwargs):
    """A currently-effective resolved alert covering part of tile 0/0/0."""
    geom = MultiPolygon(Polygon(((0, 0), (0, 20), (20, 20), (20, 0), (0, 0))))
    # backdate: inside the test transaction, Postgres now() is frozen at
    # transaction start, so a "now" effective time would never satisfy
    # effective <= now()
    past = timezone.now() - timedelta(hours=1)
    return create_event_chain(
        authority or create_source_authority(),
        sent=past,
        infos=[{"effective": past, "expires": past + timedelta(days=1)}],
        resolved_kwargs={"geom": geom, "centroid": Point(10, 10), **resolved_kwargs},
    )


class TileFunctionTests(TestCase):
    def setUp(self):
        call_command("create_alerts_tile_function")

    def test_tile_function_returns_bytes_even_with_a_category_filter(self):
        # The category/country filters compare ArrayField(CharField) columns
        # (varchar[]) against text[] filter arrays with `&&`. Before the ::text[]
        # cast, `varchar[] && text[]` had no operator and the query failed at
        # plan time — for every request, filtered or not, even on an empty table.
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT capagg_alerts_tile(0, 0, 0, %s::json)",
                ['{"category": "Met", "country": "ke"}'],
            )
            result = cursor.fetchone()[0]

        self.assertIsInstance(bytes(result), bytes)  # returns an (empty) MVT, not an error

    def test_tiles_carry_the_chain_id_for_detail_links(self):
        """Popups link to /alerts/<chain>/ — the MVT properties must include it."""
        chain = _active_chain()

        tile = _tile()

        # MVT stores property keys/values as strings in the layer blob
        self.assertIn(b"chain", tile)
        self.assertIn(b"Flood Warning", tile)
        self.assertIsNotNone(chain.pk)

    def test_a_url_without_status_serves_actual_alerts_only(self):
        """External sites paste the bare tile URL — it must never render
        Test/Exercise alerts unless they are asked for by name."""
        authority = create_source_authority()
        _active_chain(authority, event="Real Flood")
        _active_chain(authority, event="Drill Flood", status="Exercise")

        tile = _tile()

        self.assertIn(b"Real Flood", tile)
        self.assertNotIn(b"Drill Flood", tile)

    def test_an_explicit_status_overrides_the_actual_default(self):
        authority = create_source_authority()
        _active_chain(authority, event="Real Flood")
        _active_chain(authority, event="Drill Flood", status="Exercise")

        tile = _tile('{"status": "Exercise"}')

        self.assertIn(b"Drill Flood", tile)
        self.assertNotIn(b"Real Flood", tile)

    def test_tiles_carry_the_authority_name_for_popups(self):
        """The slug alone ("kmd") is no use in an external site's popup."""
        _active_chain(create_source_authority(name="Kenya Meteorological Department"))

        tile = _tile()

        self.assertIn(b"authority_name", tile)
        self.assertIn(b"Kenya Meteorological Department", tile)
