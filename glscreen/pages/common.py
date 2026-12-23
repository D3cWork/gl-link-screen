"""What several pages show the same way."""

from .. import fmt
from .. import theme as t
from ..words import n_, tr, words_of

HEALTH = {"healthy": n_("Healthy"), "partial": n_("Partial"), "critical": n_("Critical")}


def health_word(level):
    """"Healthy", "Partial", "Critical", in the screen's language."""
    return tr(HEALTH[level]) if level in HEALTH else (level or "").title()


def in_use(wan):
    """The uplink carrying traffic: the first online one in priority order."""
    ifaces = sorted((wan or {}).get("interfaces") or [], key=lambda i: i.get("priority", 99))
    return next((i for i in ifaces if i.get("online")), None)


def health_of(store):
    """(level, a line about it) from the full health, else the snapshot's summary."""
    h = store.get("health")
    if h:
        issues = h.get("issues") or []
        if issues:
            return h.get("level"), words_of(issues[0], "text")
        services = h.get("services") or []
        running = sum(1 for s in services if s.get("state") == "running")
        return h.get("level"), tr("%lld of %lld services running", running, len(services))
    summary = ((store.get("snapshot") or {}).get("system") or {}).get("health")
    if summary:
        return summary.get("level"), words_of(summary, "issue", "issue_words") or tr(
            "%lld of %lld services running", summary.get("running") or 0, summary.get("watched") or 0)
    return None, tr("Not reported yet")


def usage_share(slot):
    u, lim = slot.get("usage_bytes"), slot.get("limit_bytes")
    return u / max(lim, 1) if u is not None and lim else None


def slot_tile(app, slot):
    """A SIM as Overview's tile shows it."""
    label = fmt.slot_label(slot["slot"])
    sig = slot.get("signal") or {}
    bars = sig.get("bars")
    parts = [sig["network_type"]] if sig.get("network_type") else []
    share = usage_share(slot)
    if share is not None:
        parts.append(tr("%@ used", fmt.percent(share)))
    elif slot.get("usage_bytes") is not None:
        parts.append(tr("%@ used", fmt.data(slot['usage_bytes'])))

    def open_slot():
        from .cellular import Slot
        app.push(Slot(app, slot["slot"]))

    return {"icon": "signal", "caption": label,
            "tint": t.LABEL2 if bars is None else (t.ORANGE if bars <= 1 else t.GREEN),
            "value": slot.get("operator") or label,
            "detail": slot.get("failure") or " · ".join(parts) or tr("No signal"),
            "detail_tint": t.ORANGE if slot.get("failure") else t.LABEL2,
            "meter": share, "meter_tint": t.ORANGE if (share or 0) > 0.85 else t.BLUE,
            "tap": open_slot}
