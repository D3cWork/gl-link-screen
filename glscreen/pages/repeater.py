"""Wi-Fi Repeater: networks nearby, joining one (with the keyboard for a password), as the app's
Wi-Fi uplink page does. Saved networks join without asking."""

import threading

from .. import draw as dr
from .. import theme as t
from ..app import Page
from ..words import n_, tr


def strength(dbm):
    if dbm is None:
        return 0
    return 4 if dbm >= -55 else 3 if dbm >= -65 else 2 if dbm >= -75 else 1


class Repeater(Page):
    title = n_("Wi-Fi Repeater")

    def __init__(self, app, back="Internet"):
        super().__init__(app)
        self.back_title = back
        self.result = None
        self.error = None
        self.scanning = False

    def appear(self):
        self.scan()

    def scan(self):
        if self.scanning:
            return
        self.scanning = True
        self.changed()

        def run():
            try:
                self.result = self.store.client.call("GET", "/v1/wan/repeater/networks", timeout=30)
                self.error = None
            except Exception as e:
                self.error = str(e)
            finally:
                self.scanning = False
                self.changed()
        threading.Thread(target=run, daemon=True).start()

    def paint(self, p):
        p.back(self.back_title, self.app.pop)
        p.large_title(tr("Wi-Fi Repeater"), detail=tr("Scanning…") if self.scanning else None)
        if self.error:
            p.note(self.error, t.ORANGE)
        r = self.result or {}
        nets = sorted(r.get("available") or [], key=lambda n: -(n.get("signal") or -200))
        seen, rows = set(), []
        for n in nets:
            if not n.get("ssid") or n["ssid"] in seen:
                continue
            seen.add(n["ssid"])
            pills = [(tr("Joined"), t.GREEN)] if n.get("connected") else ([(tr("Saved"), t.LABEL2)] if n.get("saved") else [])
            rows.append({"label": n["ssid"], "pills": pills,
                         "icon": "lock" if n.get("secured") else "wifi",
                         "icon_tint": t.LABEL2,
                         "bars": (strength(n.get("signal")), n.get("band")),
                         "tap": None if n.get("connected") else (lambda n=n: self._join(n)),
                         "chevron": False})
        if rows:
            p.section(tr("Networks Nearby"))
            p.group(rows[:30])
        elif not self.scanning and self.result is not None:
            p.note(tr("No networks found."))
        p.button(tr("Scan Again"), self.scan)

    def _join(self, n):
        ssid = n["ssid"]

        def connect(password=None):
            body = {"ssid": ssid, "bssid": n.get("bssid"), "remember": True}
            if password:
                body["password"] = password
            self.app.act(tr("Joining %@…", ssid),
                         lambda: self.store.client.call("POST", "/v1/wan/repeater/connect", body, timeout=60),
                         tr("Joined %@", ssid), refresh=("wan", "wifi"))

        if n.get("secured") and not n.get("saved"):
            from .keyboard import Keyboard
            self.app.push(Keyboard(self.app, tr("Password for %@", ssid), tr("Join"),
                                   lambda pw: (self.app.pop(), connect(pw)), secret=True, min_len=8))
        else:
            self.app.confirm(tr("Join %@?", ssid), tr("The router's internet moves to this network."),
                             tr("Join"), connect)
