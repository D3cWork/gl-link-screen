"""Numbers and dates in words, as the app writes them, in the screen's language (words.py).

The router's C library has only the C locale, so `strftime`'s names are English whatever the
language: the names here are the screen's own.
"""

import time

from . import words
from .words import n_, tr

# Weekdays from Monday, as `tm_wday` counts; months from January.
_DAYS = {
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
    "zh-Hans": ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"),
    "zh-Hant": ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"),
    "ja": ("月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"),
    "es": ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"),
    "fr": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
}
_SHORT_DAYS = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "zh-Hans": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "zh-Hant": ("週一", "週二", "週三", "週四", "週五", "週六", "週日"),
    "ja": ("月", "火", "水", "木", "金", "土", "日"),
    "es": ("lun", "mar", "mié", "jue", "vie", "sáb", "dom"),
    "fr": ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."),
}
_MONTHS = {
    "en": ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"),
    "es": ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"),
    "fr": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"),
}
_SHORT_MONTHS = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "es": ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"),
    "fr": ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.",
           "nov.", "déc."),
}


def _lang():
    return words.current()


def _cjk():
    return _lang().startswith(("zh", "ja"))


def _decimal(s):
    """A decimal as the language writes it: "7,31" in Spanish and French."""
    return s.replace(".", ",") if _lang() in ("es", "fr") else s


def data(n):
    """Bytes, decimal as iOS counts them: "7.31 GB", "400.5 MB" ("7,31 Go" in French)."""
    if n is None:
        return "—"
    units = ("To", "Go", "Mo", "Ko") if _lang() == "fr" else ("TB", "GB", "MB", "KB")
    for unit, size in zip(units, (1e12, 1e9, 1e6, 1e3)):
        if n >= size:
            v = n / size
            num = f"{v:.2f}" if v < 10 else f"{v:.1f}" if v < 100 else f"{v:.0f}"
            return f"{_decimal(num)} {unit}"
    return tr("%lld bytes", int(n))


def span(seconds):
    """A short duration: "45s", "12m", "3h 5m", "2d 4h"."""
    s = int(seconds or 0)
    if s < 60:
        return tr("%llds", s)
    m = s // 60
    if m < 60:
        return tr("%lldm", m)
    h, m = divmod(m, 60)
    if h < 24:
        return tr("%lldh %lldm", h, m) if m else tr("%lldh", h)
    d, h = divmod(h, 24)
    return tr("%lldd %lldh", d, h) if h else tr("%lldd", d)


def clock(lt):
    return time.strftime("%H:%M", lt)


def weekday(lt, short=True):
    names = (_SHORT_DAYS if short else _DAYS).get(_lang(), _DAYS["en"])
    return names[lt.tm_wday]


def short_day(i):
    """Monday's short name for 0, Sunday's for 6."""
    return _SHORT_DAYS.get(_lang(), _SHORT_DAYS["en"])[i]


def join(items):
    """"a, b, c"; "a、b、c" in Chinese and Japanese, as gllinkd's lists."""
    return ("、" if _cjk() else ", ").join(items)


def day_month(lt):
    """"22 Dec", "12月22日", "22 déc."."""
    if _cjk():
        return f"{lt.tm_mon}月{lt.tm_mday}日"
    months = _SHORT_MONTHS.get(_lang(), _SHORT_MONTHS["en"])
    return f"{lt.tm_mday} {months[lt.tm_mon - 1]}"


def long_date(lt):
    """The lock screen's date: "Tuesday 22 December", "12月22日 星期二", "martes, 22 de diciembre"."""
    lang = _lang()
    day = weekday(lt, short=False)
    if _cjk():
        return f"{lt.tm_mon}月{lt.tm_mday}日 {day}"
    month = _MONTHS.get(lang, _MONTHS["en"])[lt.tm_mon - 1]
    if lang == "es":
        return f"{day}, {lt.tm_mday} de {month}"
    return f"{day} {lt.tm_mday} {month}"


def ago(ts):
    if not ts:
        return ""
    d = time.time() - ts
    lt = time.localtime(ts)
    if d < 60:
        return tr("Now")
    if d < 86400:
        return tr("%@ ago", span(d)) if d < 3600 else clock(lt)
    if d < 7 * 86400:
        return weekday(lt)
    return day_month(lt)


def percent(f):
    if f is None:
        return "—"
    return tr("%lld%%", round(f * 100))


SLOT_LABEL = {"sim1": n_("SIM 1"), "sim2": n_("SIM 2"), "esim": n_("eSIM")}
UPLINK = {"ethernet": n_("Ethernet"), "repeater": n_("Wi-Fi"), "tethering": n_("USB Tethering"),
          "cellular": n_("Cellular")}
UPLINK_ICON = {"ethernet": "ethernet-port", "repeater": "wifi", "tethering": "usb",
               "cellular": "radio-tower"}


def slot_label(slot):
    """"SIM 1", "eSIM", in the screen's language."""
    return tr(SLOT_LABEL[slot]) if slot in SLOT_LABEL else slot


def uplink(kind):
    return tr(UPLINK[kind]) if kind in UPLINK else kind
