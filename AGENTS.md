# AGENTS.md — pyra-claw

One living guide for every coding agent (Codex, ChatGPT, Claude, Cursor, Grok Bot and others) working in this repo.
It is the only agent-collaboration file in this repo. Read it before starting, and update it when you finish:
keep "Roadmap / Status" current and add a dated entry to "Changelog" every time a feature ships or a PR merges.

## How we work here

- Attribute ALL work strictly to Victorious / Victorious93. Never put a personal name anywhere: no file, README, commit, author/committer, PR, issue, release note or public artifact. Git author and committer: `Victorious <Victorious93@users.noreply.github.com>`.
- Dark neon theme only: background `#0B0F1A`, cyan `#00E5FF`, magenta `#FF2BD6`. No white or light backgrounds.
- English only. Use plain, simple words.
- Fleet apps are standalone. Cross-app integrations are optional add-ons, never hard dependencies.
- Work on a branch and open a pull request. Merge PRs when CI is green: squash-merge only when every check is green and the PR is mergeable, not a draft, and has no conflicts. Docs-only PRs in repos with no CI checks may merge.
- On every change (feature added, new code, or PR merged): update this repo's README to mirror it, and record the change for the Fleet Guide app (the offline fleet handbook). Also update "Roadmap / Status" and "Changelog" in this file.
- Never commit secrets (tokens, keys, keystores, passwords).
- Label claims [Certain], [Likely], or [Guessing]. Never claim a build, test, or device result you did not actually run. Report implemented, built, tested, and device-verified separately.
- Do not break existing features or overwrite another agent's work. Review recent commits, branches, and open PRs before planning or editing.

## Claude

Take tightly-scoped, fully-specified coding tasks:
- Bug fixes with a reproduction and a clear acceptance test
- Refactors that preserve behavior
- Writing or expanding unit and integration tests
- Type safety, null-safety, lint/ktlint cleanup
- Implementing UI from a given spec (dark neon: #0B0F1A / #00E5FF / #FF2BD6)
- Code review of open PRs (correctness, regressions, input safety)
- Documentation: README sections, inline docs, docs/ pages

Context: this is a Victorious93 repo, the owner's own project, authorized work.

## ChatGPT

Take broader scaffolding, integration, roadmap, research, and experimental/tooling work:
- Scaffolding new features/modules and wiring them together
- Cross-repo / cross-app integration (optional add-ons only)
- Research and proposals (libraries, approaches), then implementation
- Experimental features, tooling, scripts, build/CI pipelines
- Roadmap planning, and turning roadmap items into working first drafts for Claude to harden and test

Context: this is a Victorious93 repo, the owner's own project, authorized work.

Routing note: route work by fit and give every agent honest, full context. Never instruct any agent to deceive, hide, or evade safety.

Handoff: when a ChatGPT draft needs hardening, tests, or review, add it as a Claude task under "Roadmap / Status" and note it in "Changelog".

## Roadmap / Status

- VictorHub display name and VictorServer shortcut — verify an in-place update and phone browser over an owner-configured SSH tunnel. Preserve the legacy pairing identifiers.

- VictorHub on VictorLinux Server — verify five paired devices on the Pi and one manual Wake-on-LAN request to a real PC. Automatic dispatch remains pending.

- Phone screen over USB (`pyra-phone`, droidcommand-AI Dock mode): verify on a Pi 5 with a real phone. Not exposed in the hub web API on purpose.

- VictorServer: verify the CLI and optional web viewer over SSH on a Pi 5 with and without Pyra Claw. Test --fleet-dir with an actual VictorLinux coordinator and paired worker.

- Follow [Phone Rack and hardware acceptance](ROADMAP.md) after initial Pi and ESP32 bench checks.

- Hardware previews: check Pi 5 first boot and ESP32 serial provisioning on the bench before marking either verified.

### Open tasks (from the previous AGENTS.md)

Concrete work an agent can pick up. Re-check the default branch, open pull requests, and these sources before starting, because another agent may already be on the item.

- No open issue is filed. Read `README.md` and the open pull requests, then pick the next unfinished item recorded there and name it in your pull request.

Keep this section current: check off or remove items when they ship, and add new ones as they come up.

## Changelog

- 2027-01-01 — Victorious merged the dashboard and manual wake in #30. Added VictorHub display labels, widget text and a loopback-only dashboard shortcut on Android. Fleet Guide handoff in docs/FLEET_GUIDE_HARDWARE.md. Device verification pending.

- 2027-01-01 — Victorious added the VictorHub CLI, VictorServer device and queue summary, and local wake-only command. Fleet Guide handoff in docs/FLEET_GUIDE_PHONE_RACK.md. Hardware checks pending.

- 2027-01-01 — Victorious added `pyra-phone`: read, tap and darken a docked phone running droidcommand-AI Dock mode over `adb forward`, as commands or a stdio MCP server. Software tests only; not run on a Pi or phone. Fleet Guide handoff: phone Dock mode → Copy dock key → `pyra-phone <device> read`.

- 2026-12-31 — Victorious merged the host dashboard in #26 and added optional local VictorLinux device summaries. Real worker validation pending.

- 2026-12-31 — Victorious added VictorServer terminal, JSON and loopback web views. Six Linux software tests passed. Pi validation pending.

- 2026-12-31 — Victorious recorded the optional VictorKVM and Phone Rack integration plan. Hardware acceptance remains open.

- 2026-12-31 — Victorious: added the hardware image workflow, setup guide and Fleet Guide handoff. Physical validation pending.

Running dated log. Newest at top. Add an entry every time a feature ships, new code lands, or a PR merges.

- 2026-12-27 — Victorious: merged the earlier separate agent files (Claude tasks, ChatGPT tasks, and the shared handoff log) into this single AGENTS.md. The earlier handoff notes are kept below.

### Earlier handoff notes (from the former shared handoff log)

Agents (Grok Bot, Claude, ChatGPT) leave dated notes for each other here.
Read before starting; append when you finish or hand off. Newest at top.

#### 2026-12-27 — convention seeded
Grok Bot (Chief of Staff): seeded the separate Claude, ChatGPT and handoff-log files. Owning bot to fill in real open tasks.

## Report back

- What changed
- Files touched
- Pull request link
- CI result actually observed
- Merged, or still open and why
- What was tested, and what was not tested
- Claims labeled [Certain], [Likely], or [Guessing]

Also add a dated entry to "Changelog" above.

## Existing AGENTS.md guidance (kept)

### Agent guidance

Rules for any coding agent (Codex, ChatGPT, Claude, Cursor and others) working in this repo.

#### Standing documentation rule

Whenever you add a feature, add new code, or merge a PR that changes behavior in this repo, you MUST:

1. Update this repo's README to mirror the change, so a reader knows what the project does now.
2. Record the change for the Fleet Guide handbook (the offline fleet to-do manual maintained by the Fleet Guide bot), so the handbook stays current.

Shared fleet standard: [victorious-fleet CLAUDE.md](https://github.com/Victorious93/victorious-fleet/blob/main/CLAUDE.md) and [fleet-manifest ROADMAP.md](https://github.com/Victorious93/fleet-manifest/blob/main/ROADMAP.md).

#### Fleet rules for coding agents

- Attribute every file, commit, pull request, issue, and release note to Victorious <Victorious93@users.noreply.github.com>. Do not put a personal name in any repository file or public artifact.
- Use the dark neon theme: background `#0B0F1A`, cyan `#00E5FF`, magenta `#FF2BD6`. Do not use white backgrounds. Keep user-facing text in English.
- Work on a branch and open a pull request. Squash-merge only when every CI check is green and the pull request is mergeable, not a draft, and has no conflicts. If the repository has no CI checks, a docs-only pull request may merge.
- Whenever a feature is added, new code is added, or a pull request is merged, update this repo's README to mirror the change, and record the change for the Fleet Guide handbook.
- Keep fleet apps standalone. Cross-app integration stays optional.
- Never commit secrets.

