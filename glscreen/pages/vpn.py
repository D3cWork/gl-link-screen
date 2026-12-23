"""VPN: the client profiles GL has, which one the router's devices go through; connecting and
disconnecting, as the app's VPN page does."""

from .. import draw as dr
from .. import theme as t
from ..app import Page
from ..words import n_, tr

STATE = {"connected": (n_("Connected"), t.GREEN), "connecting": (n_("Connecting…"), t.ORANGE),
         "off": (n_("Off"), t.LABEL2)}


class Vpn(Page):
    title = n_("VPN")
    sources = ("vpn",)

    def paint(self, p):
        p.back("More", self.app.pop)
        status = self.store.get("vpn")
        client = (status or {}).get("client") or {}
        state, tint = STATE.get(client.get("state"), ("—", t.LABEL2))
        state = tr(state)
        profiles = client.get("profiles") or []
        active = client.get("active")
        p.large_title(tr("VPN"), detail=state)
        if status is None:
            err = self.store.errors.get("vpn")
            p.note(err or tr("Loading…"), t.ORANGE if err else t.LABEL2)
            return
        if active:
            prof = next((x for x in profiles if x.get("id") == active), {})
            box = p.card(52)
            x0, y0 = box[0], box[1]
            dr.circle(p.img, x0 + 24, y0 + 26, 14, dr.mix(t.CARD, tint, 0.25))
            dr.icon(p.img, x0 + 24, y0 + 26, "shield-check" if client.get("state") == "connected" else "shield", 15, tint)
            dr.text(p.img, (x0 + 46, y0 + 23), prof.get("name") or active, t.VALUE, max_w=150)
            dr.text(p.img, (x0 + 46, y0 + 39), client.get("address") or state, t.CAPTION, t.LABEL2,
                    max_w=150)
            p.button(tr("Disconnect"), self._disconnect, t.RED)
        if not profiles:
            p.note(tr("No VPN profiles. Add one in GL-Link on your iPhone or Mac."))
            return
        p.section(tr("Profiles"))
        rows = []
        for prof in profiles:
            on = prof.get("id") == active
            kind = {"wireguard": "WireGuard", "openvpn": "OpenVPN"}.get(prof.get("kind"), "")
            rows.append({"icon": "shield", "icon_tint": tint if on else t.LABEL2,
                         "label": prof.get("name") or prof.get("id"), "check": on,
                         "detail": " · ".join(x for x in (kind, prof.get("server")) if x),
                         "tap": None if on else (lambda pr=prof: self._connect(pr)),
                         "chevron": False})
        p.group(rows)
        if client.get("kill_switch"):
            p.note(tr("Kill switch is on: devices lose the internet while the VPN is down."))

    def _connect(self, prof):
        name = prof.get("name") or prof.get("id")
        self.app.confirm(tr("Connect to %@?", name),
                         tr("Every device on the router goes through it."), tr("Connect"),
                         lambda: self.app.act(tr("Connecting to %@…", name),
                                              lambda: self.store.client.post("/v1/vpn/connect", {"profile": prof["id"]}),
                                              tr("Connected"), refresh=("vpn", "wan")))

    def _disconnect(self):
        self.app.confirm(tr("Disconnect the VPN?"), tr("Devices use the internet directly again."),
                         tr("Disconnect"), lambda: self.app.act(
                             tr("Disconnecting…"), lambda: self.store.client.post("/v1/vpn/disconnect"),
                             tr("Disconnected"), refresh=("vpn", "wan")), destructive=True)
