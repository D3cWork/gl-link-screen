# gl-link-screen

GL-Link's screen for the Mudi 7 (`glscreen/`, packed by `packaging/bundle.sh`; the plan is
`docs/screen.md` in D3cWork/gl-link).

## Its version

The screen has a semantic version of its own in `VERSION`. The app updates a router's screen
only when this changes. The rules, in full, with the history, are in
[VERSIONS.md](VERSIONS.md). In short:

- **Every pull request that changes `glscreen/` or `packaging/` bumps `VERSION` once:** minor
  for anything new (breaking changes included), patch for fixes and refactors.
- **No bump** for docs or anything else outside those two.
- **Bump against `main` at merge time;** never reuse or lower a version.
- **In each pull request:** state the version and why, and add a line to VERSIONS.md's
  history.

`gh` defaults to the upstream (robavionix) here: always pass `-R D3cWork/gl-link-screen`.
