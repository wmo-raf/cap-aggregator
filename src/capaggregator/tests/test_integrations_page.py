"""Public /integrations/ page: one code-defined page with a section per
integration, carrying values an admin can copy as shown."""

import json

from django.test import TestCase, override_settings
from django.utils.html import escape

from capaggregator.home import integrations


class IntegrationsPageTests(TestCase):
    def test_page_renders_with_a_section_per_integration(self):
        response = self.client.get("/integrations/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="geomanager"')
        self.assertContains(response, 'id="vector-tiles"')

    def test_bare_path_redirects_to_slash(self):
        response = self.client.get("/integrations")

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response.headers["Location"], "/integrations/")

    @override_settings(CAPAGG_TILES_BASE="/tiles")
    def test_relative_tiles_base_is_shown_with_this_deployments_host(self):
        response = self.client.get("/integrations/")

        # Placeholders must survive literally — geomanager substitutes them
        self.assertContains(response, "http://testserver/tiles/alerts/{z}/{x}/{y}")

    @override_settings(CAPAGG_TILES_BASE="http://localhost:3000/tiles")
    def test_absolute_tiles_base_is_shown_as_configured(self):
        response = self.client.get("/integrations/")

        self.assertContains(response, "http://localhost:3000/tiles/alerts/{z}/{x}/{y}")
        self.assertNotContains(response, "testserver/tiles")

    def test_alert_page_address_uses_this_deployments_host(self):
        response = self.client.get("/integrations/")

        self.assertContains(response, escape("http://testserver/alerts/<chain>/"))

    def test_page_carries_the_render_layers_file_verbatim(self):
        response = self.client.get("/integrations/")

        self.assertContains(response, escape(integrations.render_layers_json()))

    def test_render_layers_file_is_the_json_geomanager_accepts(self):
        layers = json.loads(integrations.render_layers_json())

        self.assertTrue(layers)
        for layer in layers:
            # The viewer only makes its own generated ids clickable
            self.assertNotIn("id", layer)
            self.assertIn(layer["source-layer"], {"alerts", "alert_centroids"})

    def test_site_header_links_to_the_page(self):
        response = self.client.get("/integrations/")

        self.assertContains(response, 'href="/integrations/"')
