import json
import re

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from lxml import etree

from capaggregator.alerts.models import Alert, EventChain, ResolvedAlert


def alert_detail(request, chain_id):
    """Chain-canonical alert page: one stable URL per event chain, rendering the
    resolved current state (survives Alert → Update → Cancel supersession)."""
    chain = get_object_or_404(
        EventChain.objects.select_related("authority", "latest_alert", "resolved"),
        pk=chain_id,
    )
    infos = chain.latest_alert.infos.prefetch_related("areas")
    resolved = chain.resolved
    is_expired = bool(
        not chain.is_cancelled and resolved.expires and resolved.expires < timezone.now()
    )
    return render(
        request,
        "capagg_alerts/alert_detail.html",
        {
            "chain": chain,
            "resolved": resolved,
            "alert": chain.latest_alert,
            "infos": infos,
            "is_expired": is_expired,
            # GeoJSON for the progressive-enhancement area map (json_script)
            "area_geojson": json.loads(resolved.geom.geojson) if resolved.geom else None,
            "timeline": chain.alerts.order_by("sent"),
            "related": (
                ResolvedAlert.objects.filter(authority=chain.authority)
                .exclude(chain=chain)
                .select_related("chain")
                .order_by("-effective")[:5]
            ),
        },
    )


def alert_version(request, chain_id, alert_id):
    """A single immutable message in the chain, rendered — with a superseded
    banner unless it is the latest."""
    alert = get_object_or_404(
        Alert.objects.select_related("chain__authority"), pk=alert_id, chain_id=chain_id
    )
    chain = alert.chain
    return render(
        request,
        "capagg_alerts/alert_version.html",
        {
            "chain": chain,
            "alert": alert,
            "infos": alert.infos.all(),
            "is_current": chain.latest_alert_id == alert.pk,
        },
    )


def _chain_latest_alert(chain_id):
    chain = get_object_or_404(
        EventChain.objects.select_related("authority", "latest_alert__raw_message"), pk=chain_id
    )
    alert = chain.latest_alert
    alert.chain = chain
    return alert


def _chain_message(chain_id, alert_id):
    return get_object_or_404(
        Alert.objects.select_related("chain__authority", "raw_message"), pk=alert_id, chain_id=chain_id
    )


def _download_filename(alert):
    """A header-safe filename from the authority-supplied identifier."""
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", alert.identifier or "").strip("-._")[:120]
    return f"{stem or f'alert-{alert.pk}'}.xml"


def _xml_response(request, alert):
    """The stored CAP XML, never rewritten. Authorities ship an
    `<?xml-stylesheet?>` pointing at their own site, which browsers refuse to
    apply cross-origin (blank page) — so people are sent to the source viewer
    instead and this stays the verifiable artifact for machines."""
    response = HttpResponse(alert.raw_message.xml, content_type="application/xml; charset=utf-8")
    response["X-Robots-Tag"] = "noindex"
    if request.GET.get("download"):
        response["Content-Disposition"] = f'attachment; filename="{_download_filename(alert)}"'
    return response


def _indented(xml):
    """The document re-indented for reading, or None if it will not parse.
    Display only: element text is left alone, but quoting, the XML declaration
    and whitespace between tags differ from what the authority sent."""
    try:
        root = etree.fromstring(xml.encode(), etree.XMLParser(resolve_entities=False, no_network=True))
    except (etree.XMLSyntaxError, ValueError):
        return None
    etree.indent(root, space="  ")
    # lxml puts nothing between the nodes around the root (declaration,
    # stylesheet instruction, comments), so lay them out one per line.
    declaration = re.match(r"\s*(<\?xml\s[^>]*\?>)", xml)
    nodes = [*reversed(list(root.itersiblings(preceding=True))), root, *root.itersiblings()]
    lines = [declaration.group(1)] if declaration else []
    lines += [etree.tostring(node, encoding="unicode", with_tail=False) for node in nodes]
    return "\n".join(lines)


def _source_response(request, alert, xml_url):
    formatted = _indented(alert.raw_message.xml)
    return render(
        request,
        "capagg_alerts/alert_source.html",
        {
            "chain": alert.chain,
            "alert": alert,
            "xml": formatted or alert.raw_message.xml,
            "is_formatted": formatted is not None,
            "xml_url": xml_url,
            "is_current": alert.chain.latest_alert_id == alert.pk,
        },
    )


def alert_xml(request, chain_id):
    """The original (possibly signed) CAP XML of the chain's latest message —
    the verifiable source artifact, served unmodified."""
    return _xml_response(request, _chain_latest_alert(chain_id))


def alert_source(request, chain_id):
    """Human-readable view of the latest message's raw CAP XML."""
    return _source_response(request, _chain_latest_alert(chain_id), reverse("alert_xml", args=[chain_id]))


def alert_version_xml(request, chain_id, alert_id):
    """The original CAP XML of one immutable message in the chain."""
    return _xml_response(request, _chain_message(chain_id, alert_id))


def alert_version_source(request, chain_id, alert_id):
    """Human-readable view of one message's raw CAP XML."""
    return _source_response(
        request,
        _chain_message(chain_id, alert_id),
        reverse("alert_version_xml", args=[chain_id, alert_id]),
    )
