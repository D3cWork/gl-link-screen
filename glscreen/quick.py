"""Quick Controls, pulled down from the status bar: the app's Quick Controls tiles (Wi-Fi,
guest Wi-Fi, VPN, airplane mode, the SIM, indoor or outdoor, the lights, re-registering,
restarting) with its words, and the screen's brightness above them.

Each tile shows what's set now and asks before it changes anything, as the app's do. Only the
tiles this router has are shown. The brightness is GL's screen setting (`BRIGHTNESS` in uci
`gl_screen.generic`, as GL's web UI sets it): applied while the slider moves and saved when
it's let go, so it's kept across sleep and GL's web UI shows it."""

from urllib.parse import quote

from PIL import Image

from . import draw as dr
from . import theme as t
from .pages.cellular import Cellular, change_to as sim_change, choice_of as sim_choice

sim_choices = Cellular._choices

# What the tiles read: polled while the panel is down.
SOURCES = ("wifi", "vpn", "settings", "wan", "snapshot", "environment")
MIN_BRIGHTNESS = 10
SLIDER = (t.MARGIN, 34, t.W - t.MARGIN, 66)
TILES_TOP = 74
HANDLE_H = 18
SIM_TITLE = {"auto": "Automatic", "sim1": "SIM 1", "sim2": "SIM 2", "esim": "eSIM"}
SLOT_LABEL = {"sim1": "SIM 1", "sim2": "SIM 2", "esim": "eSIM"}


class Quick:
    """The panel: its picture (`paint`) and what a tap or the slider does there."""

    def __init__(self, app):
        self.app = app
        self.hits = []          # [(box, fn)], in the panel's coordinates
        self._tiles_img = None
        self._key = None

    @property
    def store(self):
        return self.app.store

    def name(self):
        return ((self.store.get("snapshot") or {}).get("device") or {}).get("name") or "the router"

    # -- the tiles --------------------------------------------------------------------------

    def tiles(self):
        """(key, icon, title, subtitle, tint, on, fn) for each tile this router has."""
        out = [self._wifi()]
        guests = [n for n in (self.store.get("wifi") or {}).get("networks") or [] if n.get("guest")]
        if guests:
            out.append(self._guest(guests))
        out.append(self._vpn())
        settings = self.store.get("settings") or {}
        cell = (self.store.get("wan") or {}).get("cellular")
        if cell:
            if settings.get("airplane") is not None:
                out.append(self._airplane(settings["airplane"]))
            if len(sim_choices(cell)) > 2:
                out.append(self._sim(cell))
        env = self.store.get("environment") or {}
        if env.get("supported") and env.get("mode"):
            out.append(self._environment(env["mode"]))
        if settings.get("led") is not None:
            out.append(self._lights(settings["led"]))
        if cell and settings.get("airplane") is not True:
            out.append(("reregister", "antenna", "Re-register", "About 20 s", t.GREEN, False,
                        self._reregister))
        out.append(("restart", "power", "Restart", "About 2 min", t.RED, False, self._restart))
        return out

    def _wifi(self):
        wifi = self.store.get("wifi")
        mains = [n for n in (wifi or {}).get("networks") or [] if n.get("enabled") and not n.get("guest")]
        on = bool(mains)
        names = sorted({n.get("ssid") for n in mains})
        sub = ("—" if wifi is None else "Asleep" if wifi.get("asleep") else
               names[0] if len(names) == 1 else f"{len(names)} Networks" if names else "Off")
        name = self.name()

        def tap():
            if wifi is None:
                return
            if on:
                self.app.confirm(f"Turn Off {name}'s Wi-Fi?",
                                 "Every network it broadcasts goes off, guest too. Devices on its "
                                 "Wi-Fi lose it.", "Turn Off", lambda: self._set_wifi(False), True)
            else:
                self.app.confirm(f"Turn On {name}'s Wi-Fi?",
                                 "Its main networks start broadcasting again. Guest networks stay "
                                 "as they are.", "Turn On", lambda: self._set_wifi(True))
        return ("wifi", "wifi" if on else "wifi-off", "Wi-Fi", sub, t.BLUE, on, tap)

    def _set_wifi(self, on):
        self.app.act("Turning On Wi-Fi…" if on else "Turning Off Wi-Fi…",
                     lambda: self.store.client.post("/v1/wifi/power", {"on": on}),
                     f"Wi-Fi {'On' if on else 'Off'}", refresh=("wifi",))

    def _guest(self, guests):
        on = any(n.get("enabled") for n in guests)

        def change():
            for n in guests:
                if bool(n.get("enabled")) != (not on):
                    self.store.client.put(f"/v1/wifi/networks/{quote(n['name'])}", {"enabled": not on})

        def tap():
            self.app.confirm(
                "Turn Off Guest Wi-Fi?" if on else "Turn On Guest Wi-Fi?",
                "Devices on the guest network lose it." if on else
                "Guests can join and reach the internet, but not the router or each other. Its "
                "radios restart: devices on them rejoin.",
                "Turn Off" if on else "Turn On",
                lambda: self.app.act("Guest Wi-Fi…", change, f"Guest Wi-Fi {'Off' if on else 'On'}",
                                     refresh=("wifi",)), on)
        return ("guest", "users", "Guest Wi-Fi", guests[0].get("ssid") if on else "Off", t.TEAL, on, tap)

    def _vpn(self):
        client = (self.store.get("vpn") or {}).get("client")
        state = (client or {}).get("state")
        profiles = (client or {}).get("profiles") or []
        active = next((p for p in profiles if p.get("id") == (client or {}).get("active")), None)
        on = client is not None and state != "off"
        sub = {"connected": (active or {}).get("name") or "Connected", "connecting": "Connecting…",
               "off": "No Profiles" if not profiles else "Off"}.get(state, "—")
        name = self.name()

        def tap():
            if client is None:
                return
            if on:
                self.app.confirm("Disconnect the VPN?",
                                 f"Every device on {name} reaches the internet directly again.",
                                 "Disconnect", lambda: self.app.act(
                                     "Disconnecting…", lambda: self.store.client.post("/v1/vpn/disconnect"),
                                     "VPN Off", refresh=("vpn",)), True)
            elif profiles:
                # The one connected last, as the router remembers it, else the first.
                prof = active or profiles[0]
                self.app.confirm(f"Connect to {prof.get('name')}?",
                                 f"Every device on {name} goes through it. While it's down, they "
                                 "may lose the internet.", "Connect", lambda: self.app.act(
                                     "Connecting…",
                                     lambda: self.store.client.post("/v1/vpn/connect", {"profile": prof["id"]}),
                                     f"VPN: {prof.get('name')}", refresh=("vpn",)))
            else:
                self.app.say("Import a VPN profile in GL-Link first.", t.ORANGE, 3)
        return ("vpn", "shield", "VPN", sub, t.BLUE, on, tap)

    def _airplane(self, on):
        def tap():
            if on:
                self.app.confirm("Turn Off Airplane Mode?",
                                 "The modem comes back on and reconnects to cellular within a minute.",
                                 "Turn Off", lambda: self._set_airplane(False))
            else:
                self.app.confirm("Turn On Airplane Mode?",
                                 "Its modem goes off: no cellular data or texts until it's back on.",
                                 "Turn On", lambda: self._set_airplane(True), True)
        return ("airplane", "plane", "Airplane", "Cellular Off" if on else "Off", t.ORANGE, on, tap)

    def _set_airplane(self, on):
        self.app.act("Airplane Mode…", lambda: self.store.client.put("/v1/system/airplane", {"on": on}),
                     f"Airplane Mode {'On' if on else 'Off'}", refresh=("settings", "wan", "snapshot"))

    def _sim(self, cell):
        live = next((s for s in (self.store.get("snapshot") or {}).get("slots") or [] if s.get("active")), None)
        sub = SLOT_LABEL.get((live or {}).get("slot"), "—") + (" · Auto" if cell.get("preference") == "auto" else "")
        chosen = sim_choice(cell)

        def pick(choice):
            if choice == chosen:
                return
            moves = "slot2_source" in sim_change(cell, choice)
            other = "SIM 2" if choice == "esim" else "the eSIM"
            title = SIM_TITLE[choice]
            self.app.confirm(
                "Switch SIMs Automatically?" if choice == "auto" else f"Use {title}?",
                "The router moves to the other SIM when one loses service." if choice == "auto" else
                f"Slot 2 switches to {title}: cellular drops for about a minute, and texts to {other} "
                "won't arrive until you switch back." if moves else
                "Cellular drops for about a minute while the modem switches.",
                "Switch" if choice == "auto" else f"Use {title}",
                lambda: self.app.act("Switching SIM…",
                                     lambda: self.store.client.post("/v1/wan/cellular", sim_change(cell, choice)),
                                     f"SIM: {title}", refresh=("wan", "snapshot")))

        def tap():
            self.app.choose("SIM", [(SIM_TITLE[c], c == chosen, lambda c=c: pick(c))
                                    for c in sim_choices(cell)])
        return ("sim", "card-sim", "SIM", sub, t.GREEN, live is not None, tap)

    def _environment(self, mode):
        def pick(to):
            if to == mode:
                return
            self.app.confirm(f"Switch Wi-Fi to {to.title()}?",
                             "The router restarts its Wi-Fi. Devices on it reconnect within a minute.",
                             f"Switch to {to.title()}", lambda: self.app.act(
                                 "Switching…",
                                 lambda: self.store.client.post("/v1/wifi/environment", {"mode": to}),
                                 f"Wi-Fi: {to.title()}", refresh=("environment", "wifi")))

        def tap():
            self.app.choose("Wi-Fi Environment", [(m.title(), m == mode, lambda m=m: pick(m))
                                                  for m in ("indoor", "outdoor")])
        return ("environment", "house" if mode == "indoor" else "trees", "Environment", mode.title(),
                t.TEAL, True, tap)

    def _lights(self, on):
        def tap():
            self.app.confirm("Turn Off the Lights?" if on else "Turn On the Lights?",
                             "The router's status lights go dark; it keeps working." if on else
                             "The router's status lights show its state again.",
                             "Turn Off" if on else "Turn On", lambda: self.app.act(
                                 "Lights…", lambda: self.store.client.put("/v1/system/led", {"on": not on}),
                                 f"Lights {'Off' if on else 'On'}", refresh=("settings",)))
        return ("lights", "lightbulb" if on else "lightbulb-off", "Lights", "On" if on else "Off",
                t.YELLOW, on, tap)

    def _reregister(self):
        self.app.confirm("Re-register Cellular?",
                         "The modem's radio goes off and on, then it registers with the network and "
                         "reconnects. Cellular is down for about 20 seconds; Wi-Fi and Ethernet stay up.",
                         "Re-register", lambda: self.app.act(
                             "Re-registering…", lambda: self.store.client.post("/v1/wan/cellular/reconnect"),
                             "Re-registering: back in about 20 seconds", refresh=("wan", "snapshot")))

    def _restart(self):
        self.app.confirm(f"Restart {self.name()}?",
                         "It goes offline for about two minutes. Wi-Fi, internet and texts stop until "
                         "it's back.", "Restart", lambda: self.app.act(
                             "Restarting…", lambda: self.store.client.post("/v1/system/reboot"),
                             "Restarting: back in about two minutes"), True)

    # -- drawing ----------------------------------------------------------------------------

    def paint(self, brightness):
        """The panel, the whole screen tall. The tiles are painted again only when what they
        show changes; the slider every time (it follows a finger)."""
        versions = self.store.versions
        key = tuple(versions.get(k, 0) for k in SOURCES)
        if key != self._key:
            self._tiles_img, self._tile_hits = self._paint_tiles()
            self._key = key
        img = self._tiles_img.copy()
        self._slider(img, brightness)
        self.hits = list(self._tile_hits) + [((0, t.H - HANDLE_H - 6, t.W, t.H), self.app.close_quick)]
        return img

    def _paint_tiles(self):
        img = Image.new("RGB", (t.W, t.H), dr.mix(t.BG, t.CARD, 0.35))
        dr.text(img, (t.MARGIN + 2, 24), "Quick Controls", (13, "semibold"))
        tiles = self.tiles()
        rows = (len(tiles) + 1) // 2
        avail = t.H - TILES_TOP - HANDLE_H - 4
        h = min(50, int((avail - (rows - 1) * 6) / max(rows, 1)))
        w = (t.W - 2 * t.MARGIN - 6) // 2
        hits = []
        for i, (_, icon, title, sub, tint, on, fn) in enumerate(tiles):
            x = t.MARGIN + (i % 2) * (w + 6)
            y = TILES_TOP + (i // 2) * (h + 6)
            box = (x, y, x + w, y + h)
            dr.rrect(img, box, t.RADIUS, t.CARD)
            r = min(12, h // 2 - 5)
            cx, cy = x + 6 + r, y + h / 2
            dr.circle(img, cx, cy, r, tint if on else t.FILL)
            dr.icon(img, cx, cy, icon, r + 1, t.LABEL)
            tx = cx + r + 6
            tw = x + w - tx - 4
            style = (11, "semibold") if dr.width(title, (11, "semibold")) <= tw else (10, "semibold")
            dr.text(img, (tx, cy - 1), title, style, max_w=tw)
            dr.text(img, (tx, cy + 12), sub or "", (10, "medium"), t.LABEL2, max_w=tw)
            hits.append((box, fn))
        # The handle: drag up or tap here to put it away.
        dr.rrect(img, (t.W / 2 - 18, t.H - 10, t.W / 2 + 18, t.H - 6), 2, t.LABEL3)
        return img, hits

    def _slider(self, img, brightness):
        x0, y0, x1, y1 = SLIDER
        dr.rrect(img, SLIDER, (y1 - y0) // 2, t.FILL)
        f = max(0.0, min(1.0, brightness / 100))
        fill_w = max(y1 - y0, round((x1 - x0) * f))
        lit = Image.new("L", (x1 - x0, y1 - y0), 0)
        dr.rrect(lit, (0, 0, x1 - x0, y1 - y0), (y1 - y0) // 2, 255)
        mask = Image.new("L", lit.size, 0)
        mask.paste(lit.crop((0, 0, fill_w, y1 - y0)), (0, 0))
        img.paste(t.LABEL, (x0, y0, x1, y1), mask)
        dr.icon(img, x0 + 17, (y0 + y1) / 2, "sun", 15, t.FILL if fill_w > 30 else t.LABEL2)
        dr.text(img, (x1 - 12, (y0 + y1) / 2 + 4), f"{round(brightness)}%", (11, "semibold"),
                t.FILL if fill_w > x1 - x0 - 40 else t.LABEL2, anchor="rs")

    # -- touch ------------------------------------------------------------------------------

    @staticmethod
    def on_slider(x, y):
        x0, y0, x1, y1 = SLIDER
        return x0 <= x < x1 and y0 - 6 <= y < y1 + 6

    @staticmethod
    def brightness_at(x):
        x0, _, x1, _ = SLIDER
        return max(MIN_BRIGHTNESS, min(100, round((x - x0) / (x1 - x0) * 100)))

    def tap(self, x, y):
        if not self.hits:
            self.paint(self.app.brightness)  # what's where, if it hasn't been drawn yet
        for (x0, y0, x1, y1), fn in self.hits:
            if x0 <= x < x1 and y0 <= y < y1:
                fn()
                return True
        return False
