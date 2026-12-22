"""Automations (gllinkd's `/v1/automations`): each one's state, and the quick things done to
one from the router itself: pause it for a while, resume it, turn it on or off. Making and
editing them stays in the apps, which have the room for it."""

import time
from urllib.parse import quote

from .. import fmt
from .. import theme as t
from ..app import Page

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
UPLINK = {**fmt.UPLINK, "ethernet2": "Ethernet 2"}
PAUSE_REASON = {
    "wifi_changed": "Wi-Fi was changed elsewhere",
    "environment_changed": "the Wi-Fi environment was changed elsewhere",
    "tx_power_changed": "the transmit power was changed elsewhere",
    "standby_changed": "Auto System Standby was changed elsewhere",
    "vpn_changed": "the VPN was switched elsewhere",
    "sim_changed": "the SIM was changed elsewhere",
    "leds_changed": "the lights were switched elsewhere",
    "adguard_changed": "AdGuard Home was switched elsewhere",
    "uplink_lost": "the router lost the network that started it",
}
TX = {"low": "Low", "medium": "Medium", "high": "High", "max": "Max"}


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
        return "Every day"
    if d == [1, 2, 3, 4, 5]:
        return "Weekdays"
    if d == [6, 7]:
        return "Weekends"
    return " ".join(DAYS[i - 1] for i in d if 1 <= i <= 7)


def names(items, most=2):
    items = [i for i in items if i]
    if len(items) <= most:
        return " or ".join(items)
    return f"{', '.join(items[:most])} +{len(items) - most}"


def when(ts):
    """A time to come or just gone, as the app says it: "18:30", "Tue 08:00", "3 Jan"."""
    lt, now = time.localtime(ts), time.localtime()
    if lt.tm_yday == now.tm_yday and lt.tm_year == now.tm_year:
        return time.strftime("%H:%M", lt)
    if abs(ts - time.time()) < 6 * 86400:
        return time.strftime("%a %H:%M", lt)
    return time.strftime("%-d %b", lt)


def trigger(tr):
    """(icon, what starts it) for an event or an "only if"."""
    kind = (tr or {}).get("type")
    if kind == "wifi":
        nets = names(tr.get("networks") or [])
        return ("wifi-off", f"Away from {nets}") if tr.get("away") else ("wifi", f"On {nets}")
    if kind == "time":
        days = days_text(tr.get("days"))
        if tr.get("end") is None:
            return "clock", f"At {hhmm(tr.get('start', 0))} · {days}"
        return "clock", f"{hhmm(tr.get('start', 0))}–{hhmm(tr['end'])} · {days}"
    if kind == "location":
        place = tr.get("place") or "a place"
        return "map-pin", (f"Away from {place}" if tr.get("away") else f"At {place}")
    if kind == "battery":
        return "battery-low", f"Battery at {tr.get('below')}% or less"
    if kind == "power":
        return ("plug", "Plugged in") if tr.get("plugged_in") else ("unplug", "On battery")
    if kind == "internet_down":
        return "globe", f"No internet for {tr.get('minutes')} min"
    if kind == "uplink":
        kinds = tr.get("kinds") or []
        icon = fmt.UPLINK_ICON.get(kinds[0], "globe") if len(kinds) == 1 else "globe"
        return icon, "Internet through " + names([UPLINK.get(k, k) for k in kinds])
    if kind == "devices":
        devs = names([d.get("name") or d.get("mac") for d in tr.get("devices") or []])
        if tr.get("present"):
            return "users", f"{devs} connected" if devs else "A device connects"
        mins = tr.get("minutes") or 0
        who = f"{devs} gone" if devs else "No devices"
        return "user-x", f"{who} for {mins} min" if mins else who
    return "zap", "An event this screen doesn't know"


def on_off(on):
    return "On" if on else "Off"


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
        return "wifi-off", "Wi-Fi Off"
    if kind == "wifi_on":
        return "wifi", "Wi-Fi On"
    if kind == "guest_wifi":
        return "users", f"Guest Wi-Fi {on_off(on)}"
    if kind == "wifi_environment":
        mode = a.get("mode")
        return ("trees" if mode == "outdoor" else "house"), f"Wi-Fi {str(mode).title()}"
    if kind == "wifi_tx_power":
        lv = a.get("levels") or {}
        parts = [f"{band} {TX.get(lv[k], lv[k])}" for k, band in
                 (("2g", "2.4 GHz"), ("5g", "5 GHz"), ("6g", "6 GHz")) if lv.get(k)]
        return "signal", ("Transmit Power", " · ".join(parts))
    if kind == "auto_standby":
        return "moon", f"Auto Standby {on_off(on)}"
    if kind == "vpn":
        return ("shield" if on else "shield-off"), f"{a.get('name') or 'VPN'} {on_off(on)}"
    if kind == "sim":
        pref = a.get("preference")
        return "card-sim", {"slot1": "Use SIM 1", "slot2": "Use SIM 2"}.get(pref, "Choose the SIM Itself")
    if kind == "leds":
        return ("lightbulb" if on else "lightbulb-off"), f"Lights {on_off(on)}"
    if kind == "adguard":
        return "shield-check", f"AdGuard Home {on_off(on)}"
    if kind == "notify":
        return "bell-ring", ("Notify", a.get("message") or None)
    if kind == "restart":
        return "rotate-ccw", "Restart the Router"
    return "puzzle", "An action this screen doesn't know"


def state(a):
    """(short state, a line about it, its tint), as the app's cards say it."""
    paused = a.get("paused")
    if paused:
        until = paused.get("until")
        why = PAUSE_REASON.get(paused.get("reason"))
        line = f"Paused until {when(until)}" if until else "Paused"
        return "paused", (f"{line}: {why}" if why else line), t.ORANGE
    if not a.get("enabled"):
        return "off", "Off", t.LABEL2
    st = a.get("status") or {}
    if st.get("triggered"):
        since = st.get("since")
        return "running", (f"Running since {when(since)}" if since else "Running"), t.GREEN
    last = st.get("last_run")
    return "waiting", (f"Waiting · last ran {fmt.ago(last)}" if last else "Waiting"), t.LABEL2


# -- changes ------------------------------------------------------------------------------

def set_enabled(app, a, on):
    """Its settings saved back with `enabled` changed, as `gllinkd automations on|off` does.
    Whatever this screen doesn't know about them goes back as it came."""
    spec = {k: v for k, v in a.items() if k not in ("id", "paused", "status", "action")}
    spec["enabled"] = on
    app.act("Turning On…" if on else "Turning Off…",
            lambda: app.store.client.put(f"/v1/automations/{quote(a['id'])}", spec),
            f"{a.get('name')}: {on_off(on)}", refresh=("automations",))


def pause(app, a, until):
    app.act("Pausing…",
            lambda: app.store.client.post(f"/v1/automations/{quote(a['id'])}/pause", {"until": until}),
            f"{a.get('name')}: Paused", refresh=("automations",))


def resume(app, a):
    app.act("Resuming…", lambda: app.store.client.post(f"/v1/automations/{quote(a['id'])}/resume"),
            f"{a.get('name')}: Resumed", refresh=("automations",))


def tomorrow_morning():
    """08:00 tomorrow, the router's time."""
    lt = time.localtime(time.time() + 86400)
    return int(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 8, 0, 0, 0, 0, -1)))


# -- pages ---------------------------------------------------------------------------------

class Automations(Page):
    title = "Automations"
    tab_title = "Automate"
    tab_icon = "zap"
    sources = ("automations",)

    def paint(self, p):
        items = automations(self.store)
        counts = {}
        for a in items:
            s = state(a)[0]
            counts[s] = counts.get(s, 0) + 1
        detail = " · ".join(f"{counts[k]} {k}" for k in ("running", "waiting", "paused", "off")
                            if counts.get(k))
        p.large_title("Automations", detail=detail or None)
        if self.store.get("automations") is None:
            err = self.store.errors.get("automations")
            p.note("This GL-Link has no automations yet: update it from GL-Link on your iPhone "
                   "or Mac." if err and "404" in err else "Loading…")
            return
        if not items:
            p.note("None yet. Make them in GL-Link on your iPhone or Mac: the router runs them "
                   "itself, and they show here.")
            return
        rows = []
        for a in items:
            _, line, tint = state(a)
            icon, _ = trigger(a.get("trigger"))
            rows.append({"icon": icon, "icon_tint": tint if tint != t.LABEL2 else t.BLUE,
                         "label": a.get("name") or "Automation", "detail": line,
                         "detail_tint": tint, "tint": t.LABEL if a.get("enabled") else t.LABEL2,
                         "tap": lambda i=a["id"]: self.app.push(Automation(self.app, i))})
        p.group(rows)
        p.note("Pause one, resume it or turn it off here; make and change them in GL-Link on "
               "your iPhone or Mac.")


class Automation(Page):
    """One automation: what it does, and pausing, resuming and turning it on or off."""
    sources = ("automations",)

    def __init__(self, app, aid):
        super().__init__(app)
        self.aid = aid

    def paint(self, p):
        p.back("Automations", self.app.pop)
        a = find(self.store, self.aid)
        if not a:
            p.large_title("Automation")
            p.note("It isn't on the router any more.")
            return
        kind, line, tint = state(a)
        p.large_title(a.get("name") or "Automation")
        p.note(line, tint)

        p.group([{"icon": "power", "icon_tint": t.GREEN, "label": "Enabled",
                  "switch": bool(a.get("enabled")),
                  "on_switch": lambda: self._switch(a, not a.get("enabled"))}])
        if a.get("enabled"):
            if kind == "paused":
                p.button("Resume", lambda: resume(self.app, a))
            else:
                p.section("Pause")
                p.group([
                    {"icon": "circle-pause", "icon_tint": t.ORANGE, "label": label, "chevron": False,
                     "tap": lambda u=until: pause(self.app, a, u() if callable(u) else u)}
                    for label, until in (
                        ("For 1 Hour", lambda: int(time.time()) + 3600),
                        ("For 4 Hours", lambda: int(time.time()) + 4 * 3600),
                        ("Until Tomorrow Morning", tomorrow_morning),
                        ("Until Resumed", None))])
                if kind == "running" and a.get("undo_at_end"):
                    p.note("Paused, it gives back what it changed.")

        icon, text = trigger(a.get("trigger"))
        p.section("When")
        p.group([{"icon": icon, "icon_tint": t.BLUE, "label": text}])
        if a.get("conditions"):
            p.section("Only If")
            p.group([{"icon": i, "icon_tint": t.INDIGO, "label": s}
                     for i, s in (trigger(c) for c in a["conditions"])])
        p.section("Do")
        p.group([{"icon": i, "icon_tint": t.TEAL, "label": s, "detail": d}
                 for i, s, d in (action(x) for x in a.get("actions") or [])])
        moment = (a.get("trigger") or {}).get("type") == "time" and a["trigger"].get("end") is None
        if a.get("undo_at_end") and not moment:
            p.note("Undone when it stops.")
        p.note("To change it, use GL-Link on your iPhone or Mac.")

    def _switch(self, a, on):
        st = (a.get("status") or {})
        if not on and st.get("triggered") and a.get("undo_at_end"):
            self.app.confirm(f"Turn Off {a.get('name')}?",
                             "It's running: turning it off gives back what it changed.",
                             "Turn Off", lambda: set_enabled(self.app, a, False))
        else:
            set_enabled(self.app, a, on)
