# glscreen: GL-Link on the router's screen

The Mudi 7's 240×320 touchscreen, drawn the way GL-Link's iPhone app looks, with every value
and every change going through gllinkd's API. It replaces `src/dashboard.py`, which stays
until glscreen covers what it did. The plan is `docs/screen.md` in GL-Link's repository.

## The look

| GL-Link (iOS) | Here |
|---|---|
| Dark appearance: black, `#1C1C1E` cards, iOS's system tints | `theme.py`, the same values |
| SF Pro | Inter (SIL OFL), the open face closest to it; GL's IBM Plex Sans SC for Chinese |
| SF Symbols | Lucide (ISC), drawn from its font; signal bars and the battery drawn as iOS's |
| Overview's tiles: icon, caption, value, detail, a tint filling a share | `Painter.tiles` |
| Inset grouped lists, pills ("In Use"), switches, check marks, chevrons | `Painter.group` |
| Tab bar, large titles, push and swipe-back, alerts, the spinner | `app.py` |

SF Pro and SF Symbols are licensed for Apple's platforms only, so they aren't used here.

## Pages

**Overview** (Internet, Battery, the SIM in use, Health, Devices, Uptime) · **Cellular** (the
SIMs, data this month, which SIM to use, Airplane Mode; a SIM's page) · **Automations**
(each one's state; one's page: when, only if, do, and pausing it for 1 or 4 hours, until
tomorrow morning or until resumed, resuming it, turning it on or off; making and changing them
stays in the apps) · **Messages** (conversations; one, marked read as it opens) · **More**:
Wi-Fi (networks on and off), Wi-Fi Repeater (nearby networks, joining, with the on-screen
keyboard), VPN (connect, disconnect), Alerts, Health, GL's screen, Restart. Internet's uplinks
open from Overview; **Router** (Health and the system's readings) from Overview's Health tile
and More → Health.

**Quick Controls**, pulled down from the status bar (`quick.py`): the brightness, then the
app's Quick Controls tiles with its words: Wi-Fi, Guest Wi-Fi, VPN, Airplane, SIM,
Environment, Lights, Re-register, Restart, each only where the router has it. Drag up or tap
the handle to put it away. The brightness is GL's screen setting: applied as the slider moves,
saved to uci (`gl_screen.generic.BRIGHTNESS`) when it's let go, so GL's web UI shows it too.

The tab bar has icons alone. Changes ask first (an iOS alert), run under a spinner and say how
they went.

**Live:** gllinkd's events stream (`WS /v1/events`, a small client in `api.py`) brings battery,
SIMs, the system's readings, Wi-Fi, automations and alerts as they change; the rest is read every so often,
and only while the screen is on. An alert lights the screen and says what it is.

**Sleep and the lock** (`power.py`, `lock.py`) follow GL's screen settings, set in GL's web UI:
the timeout, Always On, brightness, and the passcode, asked on waking. Dark means the
backlight and the panel off, nothing drawn, nothing polled. The power key: a tap sleeps or
wakes; held a second, it offers GL's screen. While it runs, it answers GL's low-power monitor
and web UI as `gl_screen` on ubus.

## Its version

`VERSION` at the top of this repository: a semantic version the app compares to offer an
update, bumped by every pull request that changes the screen ([VERSIONS.md](../VERSIONS.md)).

## Running it

- **On the router:** installed from GL-Link (Control → Router → Screen), which carries
  `packaging/bundle.sh`'s bundle: gllinkd adds the Python packages in `packaging/REQUIRES`,
  puts it in `/usr/share/gl-link-screen` with its service (`gl-link-screen`, crash guard in
  `run.sh`), and pairs it as "Router Screen". `toggle.sh on|off` switches the panel.
- **In the screen lab** (GL-Link's `tools/screen-lab/lab.sh`): `sync` this checkout, `pair`
  with the dev gllinkd (`just mock fixtures/fw-4.10.0`, `just dev`), `start`, then
  http://127.0.0.1:8088.
- **Pictures of every page:** `python3 -m glscreen --api … --preview DIR`.

Python 3.11 and Pillow 9.5 (GL's feed): no numpy, no other packages.

## Files

| | |
|---|---|
| `hw.py` | The panel (RGB565 through Pillow's `BGR;16`) and the touch screen (protocol B) |
| `api.py` | gllinkd's API: the client, the events stream, the store that keeps it fresh |
| `power.py`, `lock.py` | Sleep, wake, brightness, the power key, `gl_screen` on ubus; the passcode |
| `theme.py`, `draw.py`, `ui.py` | The look, the primitives, the page painter |
| `app.py` | Status bar, tab bar, navigation, gestures, alerts, the loop |
| `quick.py` | Quick Controls and the brightness, pulled down from the status bar |
| `pages/` | One module per tab |
| `fonts/` | Inter and Lucide, with their licences |
