"""Cellular: the SIMs, their data this month, which one to use, Cellular Data and Airplane
Mode; a SIM's page."""

from .. import draw as dr
from .. import fmt
from .. import theme as t
from ..app import Page
from ..ui import slot_badge
from ..words import n_, tr
from .common import usage_share

SLOT_NUMBER = {"sim1": 1, "sim2": 2, "esim": None}
CHOICES = {"auto": n_("Automatic"), "sim1": n_("SIM 1 Only"), "sim2": n_("SIM 2 Only"),
           "esim": n_("eSIM Only")}
# What "Use %@?" names: the choice without its "Only".
USES = {"auto": n_("Automatic"), "sim1": n_("SIM 1"), "sim2": n_("SIM 2"), "esim": n_("eSIM")}


def badge_for(slot, tint=t.BLUE):
    n = SLOT_NUMBER.get(slot)
    if n:
        return {"badge": slot_badge(n, tint)}
    return {"icon": "card-sim", "icon_tint": tint}


def choice_of(cell):
    pref = cell.get("preference")
    if pref == "slot1":
        return "sim1"
    if pref == "slot2":
        return "esim" if cell.get("slot2_source") == "esim" else "sim2"
    return "auto"


def change_to(cell, choice):
    """The app's `CellularConfig.change(to:)`: the preference, and slot 2's source if it moves."""
    if choice == "auto":
        return {"preference": "auto"}
    if choice == "sim1":
        return {"preference": "slot1"}
    want = "esim" if choice == "esim" else "physical"
    body = {"preference": "slot2"}
    if cell.get("slot2_source") != want:
        body["slot2_source"] = want
    return body


class Cellular(Page):
    title = n_("Cellular")
    tab_icon = "radio-tower"
    sources = ("snapshot", "wan", "plans", "settings")

    def paint(self, p):
        snap = self.store.get("snapshot") or {}
        slots = snap.get("slots") or []
        p.large_title(tr("Cellular"), detail=(snap.get("device") or {}).get("name"))
        p.section(tr("SIMs"))
        p.group([self._sim_row(s) for s in slots])
        used = [s for s in slots if s.get("usage_bytes") is not None]
        if used:
            p.section(tr("Data This Month"))
            self._data(p, used)
        cell = (self.store.get("wan") or {}).get("cellular")
        if cell:
            p.section(tr("Use"))
            p.group([self._choice_row(cell, c) for c in self._choices(cell)])
            p.note(tr("Automatic switches SIM when the one in use loses service."))
        settings = self.store.get("settings") or {}
        airplane = settings.get("airplane")
        data = settings.get("cellular_data")      # gllinkd 0.62.0
        if data is not None and not airplane:
            p.group([{"icon": "signal", "icon_tint": t.GREEN, "label": tr("Cellular Data"),
                      "switch": bool(data), "on_switch": lambda: self._data_switch(not data)}])
            p.note(tr("Off, the router doesn't use cellular for internet, even if its other connections drop. Texts still work."))
        if airplane is not None:
            p.group([{"icon": "plane", "icon_tint": t.ORANGE, "label": tr("Airplane Mode"),
                      "switch": bool(airplane), "on_switch": lambda: self._airplane(not airplane)}])
            p.note(tr("Turns the modem's radio off: no cellular data or texts."))

    def _sim_row(self, s):
        label = fmt.slot_label(s["slot"])
        row = badge_for(s["slot"], t.BLUE if s.get("present") or s.get("standby") else t.LABEL3)
        if s.get("standby"):
            row.update(label=s.get("operator") or label, pills=[(tr("Last Seen"), t.LABEL2)],
                       detail=tr("%@ · slot 2 is on the other SIM", label))
        elif not s.get("present"):
            row.update(label=label, value=tr("No SIM"), tint=t.LABEL2)
            return row
        else:
            pills = []
            if s.get("active"):
                pills.append((tr("In Use"), t.BLUE))
            else:
                pills.append((tr("Standby"), t.LABEL2))
            row.update(label=s.get("operator") or label, pills=pills)
            sig = s.get("signal") or {}
            if sig.get("bars") is not None:
                row["bars"] = (sig["bars"], sig.get("network_type"))
            if s.get("failure"):
                row.update(detail=s["failure"], detail_tint=t.ORANGE)
        row["tap"] = lambda slot=s["slot"]: self.app.push(Slot(self.app, slot))
        return row

    def _data(self, p, slots):
        h = 0
        for s in slots:
            h += 44 if s.get("limit_bytes") else 34
        box = p.card(h)
        y = box[1]
        for i, s in enumerate(slots):
            share = usage_share(s)
            cy = y + 17
            b = badge_for(s["slot"])
            if "badge" in b:
                b["badge"](p.img, t.MARGIN + 17, cy)
            else:
                dr.icon(p.img, t.MARGIN + 17, cy, "card-sim", 15, t.BLUE)
            name = s.get("operator") or fmt.slot_label(s["slot"])
            if s.get("limit_bytes"):
                value = tr("%@ of %@", fmt.data(s['usage_bytes']), fmt.data(s['limit_bytes']))
            else:
                value = fmt.data(s["usage_bytes"])
            vw = dr.text(p.img, (t.W - t.MARGIN - 12, cy + 4.5), value, t.BODY_REGULAR, t.LABEL2, anchor="rs")
            dr.text(p.img, (t.MARGIN + 34, cy + 4.5), name, t.BODY, max_w=t.W - 2 * t.MARGIN - 56 - vw)
            if share is not None:
                tint = t.ORANGE if share > 0.85 else t.BLUE
                dr.meter(p.img, (t.MARGIN + 34, y + 30, t.W - t.MARGIN - 12, y + 34), share, tint)
            row_h = 44 if s.get("limit_bytes") else 34
            if i < len(slots) - 1:
                p.img.paste(t.SEPARATOR, (t.MARGIN + 34, y + row_h - 1, t.W - t.MARGIN, y + row_h))
            y += row_h

    @staticmethod
    def _choices(cell):
        out = ["auto"]
        if cell.get("slot1_present"):
            out.append("sim1")
        if cell.get("slot2_card_present"):
            out.append("sim2")
        if cell.get("esim_chip") or cell.get("esim_present"):
            out.append("esim")
        return out

    def _choice_row(self, cell, choice):
        on = choice_of(cell) == choice
        row = {"label": tr(CHOICES[choice]), "chevron": False}
        if on:
            row["check"] = True
        else:
            row["tap"] = lambda: self.app.confirm(
                tr("Use %@?", tr(USES[choice])),
                tr("Cellular data drops for a few seconds while the modem switches."),
                tr("Switch"), lambda: self.app.act(
                    tr("Switching SIM…"),
                    lambda: self.store.client.post("/v1/wan/cellular", change_to(cell, choice)),
                    tr("Switched"), refresh=("wan", "snapshot", "plans")))
        return row

    def _data_switch(self, on):
        """GL's Data switch, through gllinkd (`PUT /v1/system/cellular-data`)."""
        def go():
            self.app.act(tr("Turning Cellular Data on…") if on else tr("Turning Cellular Data off…"),
                         lambda: self.store.client.put("/v1/system/cellular-data", {"on": on}),
                         tr("Cellular Data on") if on else tr("Cellular Data off"),
                         refresh=("settings", "snapshot", "wan"))
        if on:
            go()
        else:
            self.app.confirm(tr("Turn Off Cellular Data?"),
                             tr("The router stops using cellular for internet, also as a backup. Texts still work."),
                             tr("Turn Off"), go, True)

    def _airplane(self, on):
        def go():
            self.app.act(tr("Turning Airplane Mode on…") if on else tr("Turning Airplane Mode off…"),
                         lambda: self.store.client.put("/v1/system/airplane", {"on": on}),
                         tr("Airplane Mode on") if on else tr("Airplane Mode off"),
                         refresh=("settings", "snapshot", "wan"))
        if on:
            self.app.confirm(tr("Turn On Airplane Mode?"),
                             tr("No cellular data, texts or calls until it's off."), tr("Turn On"), go, True)
        else:
            go()


class Slot(Page):
    """One SIM: its signal, carriers, data and plan; using it."""
    title = n_("SIM")
    sources = ("snapshot", "plans", "wan")

    def __init__(self, app, slot):
        super().__init__(app)
        self.slot = slot

    def paint(self, p):
        p.back(tr("Cellular") if self.app.tab == 1 else "Overview", self.app.pop)
        snap = self.store.get("snapshot") or {}
        s = next((x for x in snap.get("slots") or [] if x.get("slot") == self.slot), None)
        label = fmt.slot_label(self.slot)
        if not s:
            p.large_title(label)
            p.note(tr("Not reported yet."))
            return
        state = tr("In Use") if s.get("active") else (tr("Last Seen") if s.get("standby") else tr("Standby"))
        p.large_title(s.get("operator") or label, detail=f"{label} · {state}")
        sig = s.get("signal") or {}
        if sig:
            carriers = sig.get("carriers") or []
            bands = " + ".join(c["band"] for c in carriers if c.get("band")) or sig.get("band")
            mhz = sum(c.get("bandwidth_mhz") or 0 for c in carriers)
            p.section(tr("Signal"))
            p.group([
                {"label": tr("Network"), "value": sig.get("network_type") or "—",
                 "bars": (sig.get("bars") or 0, None)},
                {"label": tr("Bands"), "value": tr("%lld MHz", mhz) if mhz else None,
                 "detail": bands or "—"},
                {"label": tr("RSRP"), "value": f"{sig['rsrp']} dBm" if sig.get("rsrp") is not None else "—"},
                {"label": tr("SINR"), "value": f"{sig['sinr']} dB" if sig.get("sinr") is not None else "—"},
            ])
        if s.get("usage_bytes") is not None:
            p.section(tr("Data This Month"))
            share = usage_share(s)
            rows = [{"label": tr("Used"), "value": fmt.data(s["usage_bytes"])}]
            if s.get("limit_bytes"):
                left = max(0, s["limit_bytes"] - s["usage_bytes"])
                rows.append({"label": tr("Plan"), "value": fmt.data(s["limit_bytes"]),
                             "detail": tr("%@ left · %@ used", fmt.data(left), fmt.percent(share))})
            if s.get("usage_reset_day"):
                rows.append({"label": tr("Resets"), "value": tr("Day %lld", s['usage_reset_day'])})
            p.group(rows)
        details = [(tr("Phone Number"), s.get("phone_number")), (tr("APN"), s.get("apn")),
                   (tr("IP Address"), s.get("ip"))]
        rows = [{"label": k, "value": v} for k, v in details if v]
        if rows:
            p.section(tr("SIM"))
            p.group(rows)
        cell = (self.store.get("wan") or {}).get("cellular") or {}
        if not s.get("active") and (s.get("present") or s.get("standby")) and cell:
            choice = self.slot
            p.button(tr("Use %@", label), lambda: self.app.confirm(
                tr("Use %@?", label), tr("Cellular data drops for a few seconds while the modem switches."),
                tr("Switch"), lambda: self.app.act(
                    tr("Switching SIM…"),
                    lambda: self.store.client.post("/v1/wan/cellular", change_to(cell, choice)),
                    tr("Switched"), refresh=("wan", "snapshot", "plans"))))
