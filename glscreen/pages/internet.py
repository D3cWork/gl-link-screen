"""Internet: the uplinks in the order the router tries them, and which one is in use; the mode
(failover or load balancing), the order and the weights, as the app's Internet page changes
them."""

from .. import fmt
from .. import theme as t
from ..app import Page
from ..words import n_, tr
from .common import in_use

POLICIES = {"failover": n_("Failover"), "load_balance": n_("Load Balance")}
WEIGHT_MIN, WEIGHT_MAX = 1, 10     # gllinkd's WAN_WEIGHT_MIN..=WAN_WEIGHT_MAX, as GL's UI offers
# gllinkd answers a WAN change once GL has settled and the status is read back: the app allows
# 20 s for it.
CHANGE_TIMEOUT = 30


class Internet(Page):
    title = n_("Internet")
    sources = ("wan",)

    def paint(self, p):
        p.back("Overview", self.app.pop)
        wan = self.store.get("wan") or {}
        policy = wan.get("policy")
        ifaces = sorted(wan.get("interfaces") or [], key=lambda i: i.get("priority", 99))
        p.large_title(tr("Internet"))
        if ifaces:
            # Bridged onto another router (an access point, extender, WDS) there are no uplinks
            # to order: gllinkd refuses the change then.
            p.group([{"icon": "split", "icon_tint": t.BLUE, "label": tr("Mode"),
                      "value": tr(POLICIES[policy]) if policy in POLICIES else "—",
                      "tap": lambda: self._mode_menu(policy)}])
        used = in_use(wan)
        rows = []
        for n, i in enumerate(ifaces):
            kind = i.get("kind")
            if used is i:
                pills, tint = [(tr("In Use"), t.BLUE)], t.GREEN
            elif i.get("online"):
                pills, tint = [(tr("Online"), t.GREEN)], t.GREEN
            elif i.get("available"):
                pills, tint = [(tr("Offline"), t.ORANGE)], t.ORANGE
            else:
                pills, tint = [], t.LABEL3
            detail = i.get("detail") or (tr("Not connected") if not i.get("available") else None)
            if policy == "load_balance" and i.get("weight") is not None:
                weight = tr("Weight %lld", i["weight"])
                detail = f"{weight} · {detail}" if detail else weight
            rows.append({"icon": fmt.UPLINK_ICON.get(kind, "globe"), "icon_tint": tint,
                         "label": fmt.uplink(kind), "pills": pills, "detail": detail,
                         "tap": lambda n=n: self._uplink_menu(policy, ifaces, n)})
        p.section(tr("Uplinks"))
        p.group(rows)
        p.button(tr("Wi-Fi Repeater…"), self._repeater)
        if policy == "failover":
            p.note(tr("The first one online carries the internet; the others wait in this order. Tap one to change the order."))
        elif policy == "load_balance":
            p.note(tr("Traffic is shared by weight among the ones online. Tap one to change its weight."))

    def _mode_menu(self, policy):
        options = []
        for key, name in POLICIES.items():
            options.append((tr(name), key == policy,
                            None if key == policy else (lambda key=key: self._set_policy(key))))
        self.app.choose(tr("Mode"), options)

    def _set_policy(self, policy):
        name = tr(POLICIES[policy])
        self.app.confirm(
            tr("Switch to %@?", name),
            tr("The internet may drop for a few seconds while the router switches."),
            tr("Switch"),
            lambda: self._change(tr("Switching…"), "/v1/wan/policy", {"policy": policy},
                                 tr("Switched to %@", name)))

    def _uplink_menu(self, policy, ifaces, n):
        i = ifaces[n]
        name = fmt.uplink(i.get("kind"))
        order = [x.get("kind") for x in ifaces]
        options = []
        if policy == "failover":
            if n > 0:
                options.append((tr("Use First"), False, lambda: self._change(
                    tr("Changing the order…"), "/v1/wan/primary", {"kind": i["kind"]},
                    tr("%@ first", name))))
            if n > 1:
                options.append((tr("Move Up"), False, lambda: self._reorder(order, n, n - 1)))
            if n < len(order) - 1:
                options.append((tr("Move Down"), False, lambda: self._reorder(order, n, n + 1)))
        elif policy == "load_balance":
            w = i.get("weight") or WEIGHT_MIN
            if w < WEIGHT_MAX:
                options.append((tr("More Traffic"), False, lambda: self._weight(i["kind"], w + 1)))
            if w > WEIGHT_MIN:
                options.append((tr("Less Traffic"), False, lambda: self._weight(i["kind"], w - 1)))
        if i.get("kind") == "repeater":
            options.append((tr("Wi-Fi Repeater…"), False, self._repeater))
        if options:
            self.app.choose(name, options)

    def _reorder(self, order, a, b):
        order = list(order)
        order[a], order[b] = order[b], order[a]
        self._change(tr("Changing the order…"), "/v1/wan/config",
                     {"policy": "failover", "order": order}, tr("Order changed"))

    def _weight(self, kind, weight):
        self._change(tr("Changing the weight…"), "/v1/wan/weight",
                     {"kind": kind, "weight": weight}, tr("Weight %lld", weight))

    def _change(self, label, path, body, done):
        """A WAN change through gllinkd. The screen reaches it over the loopback, so the
        change can't cut it off, whichever uplink ends up carrying the internet."""
        self.app.act(label, lambda: self.store.client.call("POST", path, body, timeout=CHANGE_TIMEOUT),
                     done, refresh=("wan", "snapshot"))

    def _repeater(self):
        from .repeater import Repeater
        self.app.push(Repeater(self.app, back="Internet"))
