from django.conf import settings
from django.views.generic import TemplateView

from capaggregator.home import integrations as content


class ExplorerView(TemplateView):
    """Shell for the explorer SPA.

    Serves every path under /explorer/ so vue-router (history mode) owns the
    map/table/authorities/notify sub-routes and deep links survive full page
    loads. The bundle is resolved by django-vite: the Vite dev server in
    dev_mode, hashed assets from the built manifest otherwise.
    """

    template_name = "capagg_home/explorer.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Rendered as a json_script the SPA reads at boot (frontend/src/lib/config.ts)
        context["capagg_config"] = {"tilesBase": settings.CAPAGG_TILES_BASE}
        return context


explorer = ExplorerView.as_view()


class IntegrationsView(TemplateView):
    """Public how-to page for sites that consume the aggregator (/integrations/).

    One page, one section per integration. Addresses are rendered for the
    deployment being viewed so an admin can copy them as shown.
    """

    template_name = "capagg_home/integrations.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # CAPAGG_TILES_BASE is a path behind nginx and a full URL in dev; the
        # {z}/{x}/{y} placeholders are appended afterwards because
        # build_absolute_uri would percent-encode the braces.
        tiles_base = self.request.build_absolute_uri(settings.CAPAGG_TILES_BASE).rstrip("/")
        context.update(
            tile_url=f"{tiles_base}/alerts/{{z}}/{{x}}/{{y}}",
            alert_page_url=self.request.build_absolute_uri("/alerts/") + "<chain>/",
            render_layers_json=content.render_layers_json(),
            legend=content.LEGEND,
            popup_fields=content.POPUP_FIELDS,
            query_params=content.QUERY_PARAMS,
            alert_properties=content.ALERT_PROPERTIES,
            centroid_properties=content.CENTROID_PROPERTIES,
        )
        return context


integrations = IntegrationsView.as_view()
