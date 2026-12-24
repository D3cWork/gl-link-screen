# GL-Link's screen

GL-Link on the GL.iNet Mudi 7's own touchscreen. The router's 240×320 panel shows what the
GL-Link app shows, in the app's look, and does the everyday things from the router itself:
switch Wi-Fi and the SIM, connect the VPN, pause an automation, read a message, turn the
brightness down.

<p align="center">
  <img src="docs/images/screencast.gif" width="240" alt="The screen: Overview, Quick Controls pulled down from the status bar, the brightness, the SIM choice, then Automations and one automation's page">
</p>

It replaces GL's own screen UI while it runs, and GL's is always one step away. Every value and
every change goes through **gllinkd**, GL-Link's service on the router. The screen never talks
to the router's ubus, uci or GL's web API for router data, so the screen, the app and GL's web
UI never disagree.

**Made for the Mudi 7 (GL-E5800)**, its panel, touch screen and power key, and running on it.
Other GL.iNet routers with a touchscreen haven't been checked, so the app offers the screen on
the Mudi 7 alone.

## What's on it

| Overview | Quick Controls | Automations |
|:---:|:---:|:---:|
| <img src="docs/images/overview.png" width="200" alt="Overview"> | <img src="docs/images/quick-controls.png" width="200" alt="Quick Controls"> | <img src="docs/images/automations.png" width="200" alt="Automations"> |
| Internet, battery, the SIM in use, Health, devices and uptime, as tiles | Pulled down from the status bar: the brightness and the app's Quick Controls | Each one's state: running, waiting, paused or off |

| An automation | More | Router |
|:---:|:---:|:---:|
| <img src="docs/images/automation.png" width="200" alt="An automation"> | <img src="docs/images/more.png" width="200" alt="More"> | <img src="docs/images/router.png" width="200" alt="Router"> |
| Pause it, resume it, turn it on or off; what starts it and what it does | Wi-Fi, the Wi-Fi Repeater, VPN, Alerts, Health, extensions, GL's screen, Restart, Power Off | Health, CPU, memory, temperature and storage |

**The tabs** (icons only): **Overview** · **Cellular** (the SIMs, data this month, which SIM to
use, Cellular Data, Airplane Mode) · **Automations** · **Messages** (conversations, marked read as they open) ·
**More**.

**Quick Controls:** drag down from the status bar, on any page. The brightness slider comes
first: it applies as it moves and is saved to GL's screen setting when you let go, so GL's web
UI shows it too. Then the app's tiles, with its words: Wi-Fi, Guest Wi-Fi, VPN, Airplane, SIM,
Environment, Lights, Re-register and Restart, each only where the router has it. Drag up or tap
the handle to put it away.

**Automations:** they're made and changed in the GL-Link app, and the router runs them. From the
screen you can pause one for an hour, four hours, until tomorrow morning or until it's resumed;
resume it; or turn it on or off. Turning off one that's running warns first when stopping it
gives back what it changed.

**Changes ask first.** Anything that changes the router asks in an alert, runs under a spinner
and says how it went.

| Choosing | Asking first | Typing |
|:---:|:---:|:---:|
| <img src="docs/images/sim-choice.png" width="200" alt="The SIM choice"> | <img src="docs/images/confirm.png" width="200" alt="Turn off Wi-Fi?"> | <img src="docs/images/keyboard.png" width="200" alt="The keyboard"> |

| Wi-Fi | VPN | The passcode |
|:---:|:---:|:---:|
| <img src="docs/images/wifi.png" width="200" alt="Wi-Fi"> | <img src="docs/images/vpn.png" width="200" alt="VPN"> | <img src="docs/images/lock.png" width="200" alt="The passcode"> |

**Live.** Battery, the SIMs, the system's readings, Wi-Fi, automations and alerts arrive from
gllinkd's events stream as they change. The rest is read every so often, and only while the
screen is on. An alert lights the screen and says what it is.

**Sleep, the passcode and the power key** follow GL's screen settings, set in GL's web UI: the
timeout, Always On, the brightness and the passcode, asked on waking. Asleep means the backlight
and the panel off, nothing drawn and nothing polled. Tap the power key to sleep or wake; hold it
for a second, unlocked, for **Power Off**, **Restart** or GL's screen. Power Off is also in
**More**, with Restart (it needs gllinkd 0.61.0); whoever powers the router off, here, in the app
or in GL's web UI, the screen says so until it goes dark.

The pictures come from the screen's own renderer, fed made-up data.

## Installing and updating

You need the **GL-Link app** on an iPhone or Mac
([D3cWork/gl-link-app](https://github.com/D3cWork/gl-link-app)), with the Mudi 7 added and
gllinkd on it.

1. In the app: **Control → Router → Screen → Install GL-Link's Screen**, and type the router's
   admin password. The app carries the screen. gllinkd installs the Python packages it needs from
   GL's feed (the router needs internet for that, once; it takes a minute or two), puts the
   screen in `/usr/share/gl-link-screen` with its service (`gl-link-screen`), and pairs it as a
   device of its own called "Router Screen", which you can revoke like any other.
2. Installing doesn't switch the panel. Choose **GL-Link's Screen** on the same page; switch back
   to **GL's Screen** there, or **Remove** GL-Link's, at any time.

**Updates go by version.** The app offers **Update GL-Link's Screen** only when the screen it
carries has a higher [`VERSION`](VERSION) than the router's. The same version is the same screen,
whatever commit it was built from. The rules are in [VERSIONS.md](VERSIONS.md).

**Getting GL's screen back.** GL's screen stays installed. Switch to it by holding the power key
for a second and choosing **Use GL's Screen**, from **More → Use GL's Screen**, or in the app. If GL-Link's screen fails three times in a row, the
panel goes back to GL's on its own.

## How it works

| | |
|---|---|
| Drawing | Pillow onto the framebuffer (`/dev/fb0`, RGB565). No images and no UI framework: every icon, tile and switch is drawn at runtime |
| The look | The app's dark appearance and iOS's tints; Inter for SF Pro, Lucide for SF Symbols, GL's IBM Plex Sans SC for Chinese |
| Touch | Taps, scrolling, swipe back, and the pull-down from the status bar |
| Languages | The one picked in GL's web UI (uci `oui-httpd.main.lang`), as GL's own screen: English, Simplified and Traditional Chinese, Japanese, Spanish and French; any other is English. A change applies within 30 s |
| Data | gllinkd's API on the router (`https://127.0.0.1:9443`), with a token limited to what the screen does |
| Requirements | Python 3.11 and Pillow 9.5 from GL's feed (no numpy, no other packages); gllinkd 0.57.0 or later for the automation controls, 0.60.0 for gllinkd's own words (refusals, alerts, Health) in the screen's language |

The developer's guide, with the files and running the screen without a router, is
[glscreen/README.md](glscreen/README.md). In short:

- **The screen lab** (GL-Link's `tools/screen-lab/lab.sh`) runs it in a browser against a dev
  gllinkd: `sync`, `pair`, `start`, then http://127.0.0.1:8088.
- **Pictures of every page:** `python3 -m glscreen --api … --preview DIR`.

## The repository

| | |
|---|---|
| `glscreen/` | GL-Link's screen |
| `packaging/` | What GL-Link installs: `bundle.sh` packs `glscreen/` with the service, the crash guard (`run.sh`) and `toggle.sh` |
| `VERSION`, `VERSIONS.md` | The screen's version, its rules and history |
| `docs/images/` | This README's pictures |
| `src/`, `install.sh`, `init.d/`, `packages/`, `screenshots/` | The original dashboard, kept until `glscreen/` covers what it did; GL-Link doesn't install it ([src/README.md](src/README.md)) |

## Credits and licence

Forked from [robavionix/gl-e5800-dashboard](https://github.com/robavionix/gl-e5800-dashboard), a
custom dashboard for this router's screen. GL-Link's screen keeps its hard-won parts: the panel,
touch and power-key handling, the three-part sleep, the crash guard and the switch to GL's
screen. MIT, see [LICENSE](LICENSE). The fonts keep their own licences, in `glscreen/fonts/`:
Inter (SIL OFL 1.1) and Lucide (ISC).

GL.iNet, Mudi and the GL-E5800 are GL.iNet's. This project isn't made or endorsed by GL.iNet.
