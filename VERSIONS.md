# GL-Link's screen: its version

GL-Link's screen (`glscreen/` and `packaging/`) has a semantic version of its own, in
[`VERSION`](VERSION). The app compares it with the one on the router and offers an update only
when the app's is higher: **the version decides, not the commit.** Two builds with the same
version are the same screen to the app, so a change that isn't given a new version never
reaches a router.

## The rules

Before 1.0:

- **Every pull request that changes the screen bumps `VERSION` once**: anything under
  `glscreen/` or `packaging/`.
  - **Minor** (0.5.0 → 0.6.0) for anything it does that it didn't, breaking changes included.
  - **Patch** (0.5.0 → 0.5.1) for fixes, performance and refactors.
- **No bump** for this file, the README or anything else outside `glscreen/` and
  `packaging/`.
- **Bump against `main` as it is at merge time.** If another pull request took the number
  first, take the next one. Never reuse or lower a version.
- **In each pull request:** state the version and why minor or patch, and add a line to the
  history below.

`packaging/bundle.sh` writes `VERSION` into the bundle, with the commit beside it in `COMMIT`
for telling builds apart. gllinkd reports the installed `VERSION` (`GET /v1/system/screen`,
`installed`). A screen installed before versions reports its commit there, which the app counts
as older than any version.

## History

| Version | Date | Commit | What |
|---|---|---|---|
| 0.9.0 | 2026-12-26 | | Internet: the mode (Failover or Load Balance), the uplinks' order (Use First, Move Up, Move Down) and their weights, as in the app; load balancing shows as Load Balance, where it showed "—" |
| 0.8.0 | 2026-12-24 | | Cellular Data on and off, on the Cellular page, as GL's Data switch (gllinkd 0.62.0) |
| 0.7.0 | 2026-12-23 | | Power Off, in More and from holding the power key (with Restart and GL's screen); lit and saying so while the router restarts or powers off (gllinkd 0.61.0) |
| 0.6.1 | 2026-12-23 | | The passcode's empty dots are rings again, not crescents |
| 0.6.0 | 2026-12-22 | | In GL's web UI language (uci `oui-httpd.main.lang`): English, Simplified and Traditional Chinese, Japanese, Spanish, French; gllinkd's words from its own table (gllinkd 0.60.0) |
| 0.5.0 | 2026-12-22 | | A version of its own (`VERSION`): the app updates the screen only when it changes |
| 0.4.0 | 2026-12-22 | `9c68c7a` | Quick Controls from the status bar, with the brightness; icon-only tab bar (#4) |
| 0.3.0 | 2026-12-22 | `c788e70` | Automations in the Router tab's place (#3) |
| 0.2.0 | 2026-12-04 | `ac9880b` | Extensions: everyday controls only, not settings (#2) |
| 0.1.0 | 2026-11-30 | `fbd0f86` | GL-Link's screen (glscreen): the Mudi 7's panel in GL-Link's look, on gllinkd's API (#1) |

Versions before 0.5.0 were given afterwards, one per pull request; those builds report their
commit, not these numbers.
