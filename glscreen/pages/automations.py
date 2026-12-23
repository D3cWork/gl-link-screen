"""Automations (gllinkd's `/v1/automations`): each one's state, and the quick things done to
one from the router itself: pause it for a while, resume it, turn it on or off. Making and
editing them stays in the apps, which have the room for it."""

import time
from urllib.parse import quote

from .. import fmt
from .. import theme as t
from ..app import Page
from ..words import n_, tr

UPLINK = {**fmt.UPLINK, "ethernet2": n_("Ethernet 2")}
PAUSE_REASON = {
    "wifi_changed": n_("Wi-Fi was changed elsewhere"),
    "environment_changed": n_("the Wi-Fi environment was changed elsewhere"),
    "tx_power_changed": n_("the transmit power was changed elsewhere"),
    "standby_changed": n_("Auto System Standby was changed elsewhere"),
    "vpn_changed": n_("the VPN was switched elsewhere"),
    "sim_changed": n_("the SIM was changed elsewhere"),
    "leds_changed": n_("the lights were switched elsewhere"),
    "adguard_changed": n_("AdGuard Home was switched elsewhere"),
    "uplink_lost": n_("the router lost the network that started it"),
}
TX = {"low": n_("Low"), "medium": n_("Medium"), "high": n_("High"), "max": n_("Max")}


def automations(store):
    return store.get("automations") or []


def find(store, aid):
    return next((a for a in automations(store) if a.get("id") == aid), None)


# -- words --------------------------------------------------------------------------------

def hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def days_text(days):
    d = sorted(set(days or []))
    if not d or len(d) == 7:
        return tr("Every day")
    if d == [1, 2, 3, 4, 5]:
        return tr("Weekdays")
    if d == [6, 7]:
        return tr("Weekends")
    return " ".join(fmt.short_day(i - 1) for i in d if 1 <= i <= 7)


def names(items, most=2):
    items = [i for i in items if i]
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return tr("%@ or %@", items[0], items[1])
    if not items:
        return ""
    return tr("%@ +%lld", fmt.join(items[:most]), len(items) - most)


def when(ts):
    """A time to come or just gone, as the app says it: "18:30", "Tue 08:00", "3 Jan"."""
    lt, now = time.localtime(ts), time.localtime()
    if lt.tm_yday == now.tm_yday and lt.tm_year == now.tm_year:
        return fmt.clock(lt)
    if abs(ts - time.time()) < 6 * 86400:
        return f"{fmt.weekday(lt)} {fmt.clock(lt)}"
    return fmt.day_month(lt)


def trigger(trig):
    """(icon, what starts it) for an event or an "only if"."""
    kind = (trig or {}).get("type")
    if kind == "wifi":
        nets = names(trig.get("networks") or [])
        return ("wifi-off", tr("Away from %@", nets)) if trig.get("away") else ("wifi", tr("On %@", nets))
    if kind == "time":
        days = days_text(trig.get("days"))
        if trig.get("end") is None:
            return "clock", tr("At %@ · %@", hhmm(trig.get("start", 0)), days)
        return "clock", f"{hhmm(trig.get('start', 0))}–{hhmm(trig['end'])} · {days}"
    if kind == "location":
        place = trig.get("place") or tr("a place")
        return "map-pin", (tr("Away from %@", place) if trig.get("away") else tr("At %@", place))
    if kind == "battery":
        return "battery-low", tr("Battery at %lld%% or less", trig.get("below") or 0)
    if kind == "power":
        return ("plug", tr("Plugged in")) if trig.get("plugged_in") else ("unplug", tr("On battery"))
    if kind == "internet_down":
        return "globe", tr("No internet for %lld min", trig.get("minutes") or 0)
    if kind == "uplink":
        kinds = trig.get("kinds") or []
        icon = fmt.UPLINK_ICON.get(kinds[0], "globe") if len(kinds) == 1 else "globe"
        return icon, tr("Internet through %@", names([tr(UPLINK[k]) if k in UPLINK else k for k in kinds]))
    if kind == "devices":
        devs = names([d.get("name") or d.get("mac") for d in trig.get("devices") or []])
        if trig.get("present"):
            return "users", tr("%@ connected", devs) if devs else tr("A device connects")
        mins = trig.get("minutes") or 0
        who = tr("%@ gone", devs) if devs else tr("No devices")
        return "user-x", tr("%@ for %lld min", who, mins) if mins else who
    return "zap", tr("An event this screen doesn't know")


def on_off(on):
    return tr("On") if on else tr("Off")


def action(a):
    """(icon, what it does, more about it or None)."""
    icon, text = _action(a)
    if isinstance(text, tuple):
        return (icon, *text)
    return icon, text, None


def _action(a):
    kind = (a or {}).get("type")
    on = a.get("on")
    if kind == "wifi_off":
        return "wifi-off", tr("Wi-Fi Off")
    if kind == "wifi_on":
        return "wifi", tr("Wi-Fi On")
    if kind == "guest_wifi":
        return "users", tr("Guest Wi-Fi On") if on else tr("Guest Wi-Fi Off")
    if kind == "wifi_environment":
        mode = a.get("mode")
        text = {"outdoor": tr("Wi-Fi Outdoor"), "indoor": tr("Wi-Fi Indoor")}.get(mode, f"Wi-Fi {mode}")
        return ("trees" if mode == "outdoor" else "house"), text
    if kind == "wifi_tx_power":
        lv = a.get("levels") or {}
        parts = [f"{band} {tr(TX[lv[k]]) if lv[k] in TX else lv[k]}" for k, band in
                 (("2g", "2.4 GHz"), ("5g", "5 GHz"), ("6g", "6 GHz")) if lv.get(k)]
        return "signal", (tr("Transmit Power"), " · ".join(parts))
    if kind == "auto_standby":
        return "moon", tr("Auto Standby On") if on else tr("Auto Standby Off")
    if kind == "vpn":
        name = a.get("name") or "VPN"
        return ("shield" if on else "shield-off"), tr("%@ On", name) if on else tr("%@ Off", name)
    if kind == "sim":
        pref = a.get("preference")
        slot = {"slot1": "sim1", "slot2": "sim2"}.get(pref)
        return "card-sim", tr("Use %@", fmt.slot_label(slot)) if slot else tr("Choose the SIM Itself")
    if kind == "leds":
        return ("lightbulb" if on else "lightbulb-off"), tr("Lights On") if on else tr("Lights Off")
    if kind == "adguard":
        return "shield-check", tr("AdGuard Home On") if on else tr("AdGuard Home Off")
    if kind == "notify":
        return "bell-ring", (tr("Notify"), a.get("message") or None)
    if kind == "restart":
        return "rotate-ccw", tr("Restart the Router")
    return "puzzle", tr("An action this screen doesn't know")


def state(a):
    """(short state, a line about it, its tint), as the app's cards say it."""
    paused = a.get("paused")
    if paused:
        until = paused.get("until")
        why = PAUSE_REASON.get(paused.get("reason"))
        line = tr("Paused until %@", when(until)) if until else tr("Paused")
        return "paused", (tr("%@: %@", line, tr(why)) if why else line), t.ORANGE
    if not a.get("enabled"):
        return "off", tr("Off"), t.LABEL2
    st = a.get("status") or {}
    if st.get("triggered"):
        since = st.get("since")
        return "running", (tr("Running since %@", when(since)) if since else tr("Running")), t.GREEN
    last = st.get("last_run")
    return "waiting", (tr("Waiting · last ran %@", fmt.ago(last)) if last else tr("Waiting")), t.LABEL2


# -- changes ------------------------------------------------------------------------------

def set_enabled(app, a, on):
    """Its settings saved back with `enabled` changed, as `gllinkd automations on|off` does.
    Whatever this screen doesn't know about them goes back as it came."""
    spec = {k: v for k, v in a.items() if k not in ("id", "paused", "status", "action")}
    spec["enabled"] = on
    app.act(tr("Turning On…") if on else tr("Turning Off…"),
            lambda: app.store.client.put(f"/v1/automations/{quote(a['id'])}", spec),
            tr("%@: %@", a.get("name"), on_off(on)), refresh=("automations",))


def pause(app, a, until):
    app.act(tr("Pausing…"),
            lambda: app.store.client.post(f"/v1/automations/{quote(a['id'])}/pause", {"until": until}),
            tr("%@: %@", a.get("name"), tr("Paused")), refresh=("automations",))


def resume(app, a):
    app.act(tr("Resuming…"), lambda: app.store.client.post(f"/v1/automations/{quote(a['id'])}/resume"),
            tr("%@: %@", a.get("name"), tr("Resumed")), refresh=("automations",))


def tomorrow_morning():
    """08:00 tomorrow, the router's time."""
    lt = time.localtime(time.time() + 86400)
    return int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 8, 0, 0, 0, 0, -1)))


# -- pages ---------------------------------------------------------------------------------

COUNTS = {"running": n_("%lld running"), "waiting": n_("%lld waiting"),
          "paused": n_("%lld paused"), "off": n_("%lld off")}


class Automations(Page):
    title = n_("Automations")
    tab_icon = "zap"
    sources = ("automations",)

    def paint(self, p):
        items = automations(self.store)
        counts = {}
        for a in items:
            s = state(a)[0]
            counts[s] = counts.get(s, 0) + 1
        detail = " · ".join(tr(COUNTS[k], counts[k]) for k in ("running", "waiting", "paused", "off")
                            if counts.get(k))
        p.large_title(tr("Automations"), detail=detail or None)
        if self.store.get("automations") is None:
            err = self.store.errors.get("automations")
            p.note(tr("This GL-Link has no automations yet: update it from GL-Link on your iPhone or Mac.")
                   if err and "404" in err else tr("Loading…"))
            return
        if not items:
            p.note(tr("None yet. Make them in GL-Link on your iPhone or Mac: the router runs them itself, and they show here."))
            return
        rows = []
        for a in items:
            _, line, tint = state(a)
            icon, _ = trigger(a.get("trigger"))
            rows.append({"icon": icon, "icon_tint": tint if tint != t.LABEL2 else t.BLUE,
                         "label": a.get("name") or tr("Automation"), "detail": line,
                         "detail_tint": tint, "tint": t.LABEL if a.get("enabled") else t.LABEL2,
                         "tap": lambda i=a["id"]: self.app.push(Automation(self.app, i))})
        p.group(rows)
        p.note(tr("Pause one, resume it or turn it off here; make and change them in GL-Link on your iPhone or Mac."))


class Automation(Page):
    """One automation: what it does, and pausing, resuming and turning it on or off."""
    sources = ("automations",)

    def __init__(self, app, aid):
        super().__init__(app)
        self.aid = aid

    def paint(self, p):
        p.back(tr("Automations"), self.app.pop)
        a = find(self.store, self.aid)
        if not a:
            p.large_title(tr("Automation"))
            p.note(tr("It isn't on the router any more."))
            return
        kind, line, tint = state(a)
        p.large_title(a.get("name") or tr("Automation"))
        p.note(line, tint)

        p.group([{"icon": "power", "icon_tint": t.GREEN, "label": tr("Enabled"),
                  "switch": bool(a.get("enabled")),
                  "on_switch": lambda: self._switch(a, not a.get("enabled"))}])
        if a.get("enabled"):
            if kind == "paused":
                p.button(tr("Resume"), lambda: resume(self.app, a))
            else:
                p.section(tr("Pause"))
                p.group([
                    {"icon": "circle-pause", "icon_tint": t.ORANGE, "label": label, "chevron": False,
                     "tap": lambda u=until: pause(self.app, a, u() if callable(u) else u)}
                    for label, until in (
                        (tr("For 1 Hour"), lambda: int(time.time()) + 3600),
                        (tr("For 4 Hours"), lambda: int(time.time()) + 4 * 3600),
                        (tr("Until Tomorrow Morning"), tomorrow_morning),
                        (tr("Until Resumed"), None))])
                if kind == "running" and a.get("undo_at_end"):
                    p.note(tr("Paused, it gives back what it changed."))

        icon, text = trigger(a.get("trigger"))
        p.section(tr("When"))
        p.group([{"icon": icon, "icon_tint": t.BLUE, "label": text}])
        if a.get("conditions"):
            p.section(tr("Only If"))
            p.group([{"icon": i, "icon_tint": t.INDIGO, "label": s}
                     for i, s in (trigger(c) for c in a["conditions"])])
        p.section(tr("Do"))
        p.group([{"icon": i, "icon_tint": t.TEAL, "label": s, "detail": d}
                 for i, s, d in (action(x) for x in a.get("actions") or [])])
        moment = (a.get("trigger") or {}).get("type") == "time" and a["trigger"].get("end") is None
        if a.get("undo_at_end") and not moment:
            p.note(tr("Undone when it stops."))
        p.note(tr("To change it, use GL-Link on your iPhone or Mac."))

    def _switch(self, a, on):
        st = (a.get("status") or {})
        if not on and st.get("triggered") and a.get("undo_at_end"):
            self.app.confirm(tr("Turn Off %@?", a.get("name")),
                             tr("It's running: turning it off gives back what it changed."),
                             tr("Turn Off"), lambda: set_enabled(self.app, a, False))
        else:
            set_enabled(self.app, a, on)
