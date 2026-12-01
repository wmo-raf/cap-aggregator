"""Public alert detail page: chain-canonical URL serving the resolved state of
one event chain, server-rendered (indexable, complete without JavaScript)."""

from django.test import TestCase
from django.urls import reverse

from capaggregator.tests.factories import create_event_chain, create_source_authority


class AlertDetailTests(TestCase):
    def setUp(self):
        self.authority = create_source_authority(name="Kenya Met")

    def detail(self, chain):
        return self.client.get(reverse("alert_detail", args=[chain.pk]))

    def test_detail_page_shows_the_resolved_alert(self):
        chain = create_event_chain(self.authority)

        response = self.detail(chain)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Flooding expected along the coast")
        self.assertContains(response, "Flood Warning")
        self.assertContains(response, "Severe")
        self.assertContains(response, "Kenya Met")
        self.assertContains(response, "Move to higher ground.")

    def test_unknown_chain_returns_404(self):
        response = self.client.get(reverse("alert_detail", args=[999999]))

        self.assertEqual(response.status_code, 404)

    def test_multi_language_alert_renders_every_info_block_with_its_language(self):
        chain = create_event_chain(
            self.authority,
            infos=[
                {"language": "en", "headline": "Flooding expected along the coast"},
                {"language": "fr", "event": "Alerte inondation", "headline": "Inondations attendues sur la côte",
                 "description": "De fortes pluies sont attendues.", "instruction": "Rejoignez les hauteurs."},
            ],
        )

        response = self.detail(chain)

        self.assertContains(response, "Flooding expected along the coast")
        self.assertContains(response, "Inondations attendues sur la côte")
        self.assertContains(response, "Rejoignez les hauteurs.")
        # each block is labelled with its language so readers can find theirs
        self.assertContains(response, 'lang="en"')
        self.assertContains(response, 'lang="fr"')

    def test_cancelled_chain_shows_an_unmistakable_banner(self):
        chain = create_event_chain(self.authority, is_cancelled=True)

        response = self.detail(chain)

        self.assertContains(response, "cancelled")
        self.assertContains(response, "alert-status-banner")

    def test_expired_alert_shows_an_expired_banner(self):
        from datetime import timedelta

        from django.utils import timezone

        past = timezone.now() - timedelta(days=2)
        chain = create_event_chain(
            self.authority,
            sent=past,
            infos=[{"effective": past, "expires": past + timedelta(hours=6)}],
        )

        response = self.detail(chain)

        self.assertContains(response, "expired")
        self.assertContains(response, "alert-status-banner")

    def test_live_alert_shows_no_status_banner(self):
        chain = create_event_chain(self.authority)

        response = self.detail(chain)

        self.assertNotContains(response, "alert-status-banner")

    def test_xml_endpoint_serves_the_original_signed_cap_document(self):
        chain = create_event_chain(self.authority, xml='<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>abc</identifier></alert>')

        response = self.client.get(reverse("alert_xml", args=[chain.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "application/xml; charset=utf-8")
        self.assertIn("urn:oasis:names:tc:emergency:cap:1.2", response.content.decode())

    def test_xml_endpoint_404s_for_unknown_chain(self):
        response = self.client.get(reverse("alert_xml", args=[999999]))

        self.assertEqual(response.status_code, 404)

    def test_detail_uses_the_public_base_template_with_header_and_footer(self):
        chain = create_event_chain(self.authority)

        response = self.detail(chain)

        self.assertContains(response, "<header")
        self.assertContains(response, "<footer")
        # logo links home; header navigates to the explorer
        self.assertContains(response, 'alt="CAP Aggregator"')
        self.assertContains(response, "/explorer/")

    def test_detail_embeds_area_geometry_for_the_progressive_map(self):
        from django.contrib.gis.geos import MultiPolygon, Polygon

        geom = MultiPolygon(Polygon(((30, -5), (30, 5), (40, 5), (40, -5), (30, -5))))
        chain = create_event_chain(self.authority, resolved_kwargs={"geom": geom})

        response = self.detail(chain)

        self.assertContains(response, 'id="capagg-area-geojson"')
        self.assertContains(response, "MultiPolygon")

    def test_detail_omits_the_map_when_there_is_no_geometry(self):
        chain = create_event_chain(self.authority)

        response = self.detail(chain)

        self.assertNotContains(response, 'id="capagg-area-geojson"')

    def test_chain_url_is_stable_across_supersession(self):
        """The same URL keeps serving the chain after an Update replaces the
        original message — exactly when shared links must not break."""
        from capaggregator.tests.factories import create_cap_alert

        chain = create_event_chain(self.authority)
        url = reverse("alert_detail", args=[chain.pk])

        update = create_cap_alert(
            self.authority, chain=chain, msg_type="Update",
            infos=[{"headline": "Flooding now subsiding", "severity": "Moderate"}],
        )
        chain.latest_alert = update
        chain.save(update_fields=["latest_alert"])
        resolved = chain.resolved
        resolved.latest_alert = update
        resolved.headline = "Flooding now subsiding"
        resolved.severity = "Moderate"
        resolved.save()

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Flooding now subsiding")
        self.assertNotContains(response, "Flooding expected along the coast")


# What authorities really send: an XSL pointer at their own site, which a
# browser will not apply cross-origin — it paints a blank page instead.
STYLESHEET_PI = '<?xml-stylesheet type="text/xsl" href="https://met.example/cap-alert-style.xsl"?>'
STYLED_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    f"{STYLESHEET_PI}\n"
    '<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>abc</identifier></alert>'
)


class RawCapXmlTests(TestCase):
    def setUp(self):
        self.authority = create_source_authority(name="Kenya Met")
        self.chain = create_event_chain(self.authority, xml=STYLED_XML, identifier="urn:oid:2.49.0.1.404/a b?")
        self.alert = self.chain.latest_alert

    def test_detail_page_links_to_the_viewer_not_the_bare_xml(self):
        response = self.client.get(reverse("alert_detail", args=[self.chain.pk]))

        self.assertContains(response, f'href="{reverse("alert_source", args=[self.chain.pk])}"')
        self.assertNotContains(response, f'href="{reverse("alert_xml", args=[self.chain.pk])}"')

    def test_version_page_links_to_its_own_viewer(self):
        response = self.client.get(reverse("alert_version", args=[self.chain.pk, self.alert.pk]))

        self.assertContains(response, reverse("alert_version_source", args=[self.chain.pk, self.alert.pk]))

    def test_viewer_shows_the_xml_as_text_including_the_stylesheet_line(self):
        for url in (
            reverse("alert_source", args=[self.chain.pk]),
            reverse("alert_version_source", args=[self.chain.pk, self.alert.pk]),
        ):
            response = self.client.get(url)

            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.headers["Content-Type"].startswith("text/html"))
            self.assertContains(response, "&lt;?xml-stylesheet")
            self.assertContains(response, "&lt;identifier&gt;abc&lt;/identifier&gt;")
            self.assertNotContains(response, STYLESHEET_PI)
            self.assertContains(response, 'content="noindex"')

    def test_viewer_indents_the_xml_for_reading_and_says_so(self):
        response = self.client.get(reverse("alert_source", args=[self.chain.pk]))

        self.assertContains(response, "\n  &lt;identifier&gt;abc&lt;/identifier&gt;\n&lt;/alert&gt;")
        self.assertContains(response, "Indented here for reading")

    def test_viewer_keeps_the_declaration_and_stylesheet_line_on_lines_of_their_own(self):
        response = self.client.get(reverse("alert_source", args=[self.chain.pk]))

        self.assertContains(
            response,
            "&lt;?xml version=&quot;1.0&quot; encoding=&quot;utf-8&quot;?&gt;\n&lt;?xml-stylesheet",
        )
        self.assertContains(response, "?&gt;\n&lt;alert xmlns=")

    def test_viewer_leaves_element_text_untouched_when_indenting(self):
        text = "line one\n  \u2022 line two  "
        chain = create_event_chain(
            self.authority, xml=f"<alert><info><instruction>{text}</instruction></info></alert>"
        )

        response = self.client.get(reverse("alert_source", args=[chain.pk]))

        self.assertContains(response, f"&lt;instruction&gt;{text}&lt;/instruction&gt;")

    def test_viewer_falls_back_to_the_stored_text_when_the_xml_will_not_parse(self):
        chain = create_event_chain(self.authority, xml="<alert><identifier>abc</alert>")

        response = self.client.get(reverse("alert_source", args=[chain.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "&lt;alert&gt;&lt;identifier&gt;abc&lt;/alert&gt;")
        self.assertNotContains(response, "Indented here for reading")

    def test_viewer_download_button_targets_the_matching_verbatim_endpoint(self):
        response = self.client.get(reverse("alert_version_source", args=[self.chain.pk, self.alert.pk]))

        self.assertContains(
            response, reverse("alert_version_xml", args=[self.chain.pk, self.alert.pk]) + "?download=1"
        )

    def test_verbatim_endpoints_serve_the_stored_document_unchanged(self):
        for url in (
            reverse("alert_xml", args=[self.chain.pk]),
            reverse("alert_version_xml", args=[self.chain.pk, self.alert.pk]),
        ):
            response = self.client.get(url)

            self.assertEqual(response.content.decode(), STYLED_XML)
            self.assertEqual(response.headers["Content-Type"], "application/xml; charset=utf-8")
            self.assertEqual(response.headers["X-Robots-Tag"], "noindex")
            self.assertNotIn("Content-Disposition", response.headers)

    def test_download_sets_an_attachment_header_with_a_safe_filename(self):
        response = self.client.get(reverse("alert_xml", args=[self.chain.pk]) + "?download=1")

        self.assertEqual(
            response.headers["Content-Disposition"], 'attachment; filename="urn-oid-2.49.0.1.404-a-b.xml"'
        )
        self.assertEqual(response.content.decode(), STYLED_XML)

    def test_download_filename_falls_back_when_the_identifier_has_no_safe_characters(self):
        self.alert.identifier = '"/\\'
        self.alert.save(update_fields=["identifier"])

        response = self.client.get(reverse("alert_xml", args=[self.chain.pk]) + "?download=1")

        self.assertEqual(
            response.headers["Content-Disposition"], f'attachment; filename="alert-{self.alert.pk}.xml"'
        )

    def test_message_from_another_chain_404s(self):
        stranger = create_event_chain(self.authority).latest_alert

        for name in ("alert_version_xml", "alert_version_source"):
            response = self.client.get(reverse(name, args=[self.chain.pk, stranger.pk]))

            self.assertEqual(response.status_code, 404)

    def test_unknown_chain_404s_on_the_viewer(self):
        response = self.client.get(reverse("alert_source", args=[999999]))

        self.assertEqual(response.status_code, 404)
