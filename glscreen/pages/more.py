"""More: Wi-Fi, the repeater, VPN and alerts; this screen; the router's readings, and
restarting it or powering it off. Holding the power key offers the same, as a menu."""

from .. import theme as t
from ..api import ApiError
from ..app import Page
from ..words import n_, tr
from .alerts import alerts_of
from .common import health_of, health_word


def use_gl_screen(app):
    """Hands the panel to GL's screen, through gllinkd (`PUT /v1/system/screen`)."""
    app.confirm(tr("Use GL's Screen?"),
                tr("GL-Link's screen stops. Switch back from GL-Link on your iPhone or Mac."),
                tr("Use GL's"), lambda: app.act(
                    tr("Switching…"), lambda: app.store.client.put("/v1/system/screen", {"ui": "gl"}),
                    tr("GL's screen is starting")))


def restart(app):
    """Restarts the router, through gllinkd (`POST /v1/system/reboot`)."""
    def go():
        app.leaving = "restart"
        app.store.client.post("/v1/system/reboot")
    app.confirm(tr("Restart the Router?"),
                tr("Everything connected loses internet for about a minute."), tr("Restart"),
                lambda: app.act(tr("Restarting…"), go, tr("Restarting: back in about a minute")),
                destructive=True)


def power_off(app):
    """Powers the router off, through gllinkd (`POST /v1/system/poweroff`, gllinkd 0.61.0)."""
    def go():
        app.leaving = "poweroff"
        try:
            app.store.client.post("/v1/system/poweroff")
        except ApiError as e:
            app.leaving = None
            if e.status == 404:
                raise ApiError(tr("Update GL-Link on the router to power it off from here."), 404)
            raise
    app.confirm(tr("Power Off the Router?"),
                tr("Everything connected loses internet. It stays off until you hold its power key."),
                tr("Power Off"),
                lambda: app.act(tr("Powering Off…"), go, tr("Powering off")), destructive=True)


def power_menu(app):
    """What holding the power key offers, as GL's screen does: powering off or restarting the
    router, or handing the panel to GL's screen."""
    app.choose(tr("Router"), [(tr("Power Off"), False, lambda: power_off(app)),
                              (tr("Restart"), False, lambda: restart(app)),
                              (tr("Use GL's Screen"), False, lambda: use_gl_screen(app))])


class More(Page):
    title = n_("More")
    tab_icon = "ellipsis"
    sources = ("settings", "wifi", "vpn", "alerts", "ext", "health")

    def paint(self, p):
        p.large_title(tr("More"))
        wifi = self.store.get("wifi") or {}
        on = sum(1 for n in wifi.get("networks") or [] if n.get("enabled"))
        up = wifi.get("uplink")
        client = (self.store.get("vpn") or {}).get("client") or {}
        vpn_state = {"connected": tr("On"), "connecting": tr("Connecting")}.get(client.get("state"), tr("Off"))
        alerts = alerts_of(self.store)
        p.section(tr("Network"))
        p.group([
            {"icon": "wifi", "icon_tint": t.BLUE, "label": tr("Wi-Fi"),
             "value": tr("%lld on", on) if wifi else None, "tap": self._open("wifi")},
            {"icon": "radio-receiver", "icon_tint": t.GREEN, "label": tr("Wi-Fi Repeater"),
             "value": up.get("ssid") if up else tr("Off"), "tap": self._open("repeater")},
            {"icon": "shield", "icon_tint": t.INDIGO, "label": tr("VPN"), "value": vpn_state,
             "tap": self._open("vpn")},
            {"icon": "bell", "icon_tint": t.RED, "label": tr("Alerts"),
             "value": str(len(alerts)) if alerts else None, "tap": self._open("alerts")},
        ])
        from .extensions import Extension, extensions, icon_of
        exts = extensions(self.store)
        if exts:
            p.section(tr("Extensions"))
            p.group([{"icon": icon_of(x.get("symbol")), "icon_tint": t.TEAL, "label": x.get("name"),
                      "value": {"running": None, "off": tr("Off"), "crashed": tr("Stopped")}.get(x.get("state"), "…"),
                      "detail": x.get("status"),
                      "tap": lambda i=x["id"]: self.app.push(Extension(self.app, i))} for x in exts])
        p.section(tr("This Screen"))
        p.group([
            {"icon": "monitor-smartphone", "icon_tint": t.BLUE, "label": tr("Use GL's Screen"),
             "tap": lambda: use_gl_screen(self.app)},
        ])
        p.note(tr("Brightness, the timeout and the passcode are GL's screen settings, in GL's web admin panel."))
        p.section(tr("Router"))
        level, _ = health_of(self.store)
        p.group([
            {"icon": "router", "icon_tint": t.BLUE, "label": tr("Health"),
             "value": health_word(level) if level else None, "tap": self._open("router")},
            {"icon": "rotate-ccw", "icon_tint": t.ORANGE, "label": tr("Restart"), "chevron": False,
             "tap": lambda: restart(self.app)},
            {"icon": "power", "icon_tint": t.RED, "label": tr("Power Off"), "chevron": False,
             "tap": lambda: power_off(self.app)},
        ])
        fw = ((self.store.get("settings") or {}).get("firmware") or {}).get("version")
        if fw:
            p.note(tr("Firmware %@. Everything else is in GL-Link on your iPhone or Mac.", fw))

    def _open(self, which):
        def go():
            if which == "wifi":
                from .wifi import Wifi
                self.app.push(Wifi(self.app))
            elif which == "repeater":
                from .repeater import Repeater
                self.app.push(Repeater(self.app, back="More"))
            elif which == "router":
                from .router import Router
                self.app.push(Router(self.app, back="More"))
            elif which == "vpn":
                from .vpn import Vpn
                self.app.push(Vpn(self.app))
            else:
                from .alerts import Alerts
                self.app.push(Alerts(self.app))
        return go
