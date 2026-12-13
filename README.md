# Server-simulator-MC

Runs a real Minecraft server (Paper + Skript + plugins) in GitHub Actions to check that your scripts load,
without owning a server. Pick a `paper_version` that is at least the api-version of your plugins. Bot checks need a protocol library that knows that version.

## Use it from your repo

Create `.github/workflows/sim.yml` in your repo:

```yaml
name: Skript server simulation
on: [push]   # pull_request from forks gets a read-only token and cannot publish logs
jobs:
  sim:
    uses: Ahmadzero4356/Server-simulator-MC/.github/workflows/sim.yml@main
    with:
      paper_version: "26.3"                       # must be >= the plugins' api-version
      script_groups: "Core boot,claim (GriefPrevention),item admin"   # folders of .sk files
    permissions:
      contents: write                             # only if you want logs on the ci-logs branch
```

- Your scripts are the `.sk` files in the folders listed in `script_groups`.
- Plugins: GriefPrevention is bundled in `server-assets/` (GPL-3.0, see that folder's README);
  PlaceholderAPI and AuraSkills are downloaded from their GitHub releases.
- Logs of each run are pushed to the `ci-logs` branch of your repo (`server.log`, `bot-transcript.txt`).
- Versions: put `sim-versions.json` in your repo root (the `scripts` checkout root). It lists the Paper jar and each plugin jar with an `https` URL and a SHA-256. Every file is verified before the server starts; a missing or wrong checksum fails the job. Without this file, the simulator's `tools/sim/default-versions.json` is used.

```json
{
  "paper": {"version": "26.3", "url": "https://...", "sha256": "<64 hex>"},
  "plugins": [{"name": "Skript.jar", "url": "https://...", "sha256": "<64 hex>"}]
}
```

  `paper.version` must equal the workflow's `paper_version` input.

## What is checked

1. Paper starts with the plugins; Skript loads your scripts (reports `Can't understand` errors).
2. RCON runs `plugins`, `skript reload all`, and a console command, and fails if GriefPrevention is not loaded.
3. An optional Java bot joins the server (`continue-on-error`) until a protocol library supports the Paper version.

## License

Simulator code: MIT (see LICENSE). Bundled GriefPrevention jar: GPL-3.0 (see server-assets/).

## Limits

- The bot needs a protocol library that knows the Paper version; check before relying on it.
- Player-only commands and player movement are not tested by RCON checks.

## Owner scenarios (MVP)

Put `sim-scenario.json` in the folder of your caller repo's scripts (the `scripts` checkout root). The simulator runs its steps as server console commands over RCON, after the server has loaded your scripts:

```json
{"steps": [
  {"cmd": "plugins", "expect": "GriefPrevention"},
  {"cmd": "skript reload all"}
]}
```

- Only allowlisted commands run (`plugins`, `list`, `version`, `tps`, `skript …`, `adminaction …`). The allowlist is in `tools/sim/scenario.py`; a caller cannot widen it from its own repo.
- Limits: 50 steps, 200 characters per command, single line.
- `expect` is an optional substring that must appear in the output.
- Results go to `scenario-report.json`. Any failed expectation fails the job.

**Not yet supported:** moving a player. That needs a protocol client that supports the server version (planned when one is available).
