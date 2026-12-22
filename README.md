<p align="center"><img src="docs/assets/server-simulator-mc-banner.jpg" alt="Server Simulator MC" width="773"></p>

# Server-simulator-MC

A GitHub Actions workflow that starts a real Minecraft server (Paper + Skript + plugins) so you can check that your scripts load, without owning a server.

**Language:** English (this file). Arabic guide: [README.ar.md](README.ar.md).

## Quick start

Create `.github/workflows/sim.yml` in your repository:

```yaml
name: Skript server simulation
on: [push]
jobs:
  sim:
    uses: Ahmadzero4356/Server-simulator-MC/.github/workflows/sim.yml@v0.1.0
    with:
      paper_version: "26.3"                 # must be >= the api-version of your plugins
      script_groups: "Core boot,claim (GriefPrevention),item admin"
    permissions:
      contents: write                       # only if you want logs published to the ci-logs branch
```

- `paper_version`: Paper version to run. Default `26.3`.
- `script_groups`: comma-separated folders that contain your `.sk` files.
- `sim_read_token` (optional secret): a fine-grained, read-only token for this repository, needed only if the caller cannot read this repository.

Pull requests from forks get a read-only token and cannot publish logs.

## What the workflow checks

1. Paper starts with the plugins. Skript loads your scripts and reports `Can't understand` errors.
2. RCON runs the allowlisted commands from your scenario file. The job fails if an `expect` substring is missing.
3. An optional Java bot joins the server (`continue-on-error`). It is not a reliable check for the current Paper version.

## Scenario file

Put `sim-scenario.json` in your scripts folder:

```json
{"steps": [
  {"cmd": "plugins", "expect": "GriefPrevention"},
  {"cmd": "skript reload all"}
]}
```

- Only allowlisted commands run: `plugins`, `list`, `version`, `tps`, `skript ...`, `adminaction ...`. The allowlist is in `tools/sim/scenario.py`. A caller cannot widen it.
- Limits: 50 steps, 200 characters per command, one line per command.
- `expect` is an optional substring that must appear in the command output.
- Results are written to `scenario-report.json`. Any failed expectation fails the job.

### Move steps (optional)

A step may move a player instead of running a command:

```json
{"steps": [
  {"move": {"x": 0, "y": 64, "z": 0}, "fallback": {"cmd": "plugins", "expect": "GriefPrevention"}}
]}
```

- Moving a real player needs a protocol client that supports the server version. None is supported for Paper 26.3 yet, so the simulator runs the `fallback` command instead and marks the result `fallback for move`.
- A move step without a `fallback` fails with `move: unsupported on this simulator version`. It never passes silently.
- Set `SIM_PROTOCOL_CLIENT` to a client name only after one is added to `SUPPORTED_PROTOCOL_CLIENTS` in `tools/sim/scenario.py`. Naming an unsupported client is an error.

## Bundled files and downloads

- **GriefPrevention** is bundled in `server-assets/` under GPL-3.0. See `server-assets/README.md` and `server-assets/LICENSE-GPL-3.0.txt`.
- **Paper, Skript, PlaceholderAPI, AuraSkills** are downloaded at run time. Each download is checked against a SHA-256 hash, and downloads are limited to an allowlist of hosts.
- Version lists live in `tools/sim/default-versions.json`.

## Limits

- Player movement and player-only commands are **not** tested. RCON runs as the console.
- The bot needs a protocol library that supports the Paper version. Check before relying on it.
- Results show that scripts load and the listed commands respond. They do not measure performance or prove the absence of bugs.

## Repository layout

| Path | Purpose |
|---|---|
| `.github/workflows/sim.yml` | Reusable workflow |
| `tools/sim/` | Python helpers (version fetch, RCON, scenario, log check) and the bot |
| `server-assets/` | Bundled GriefPrevention jar and its GPL-3.0 license |
| `docs/` | Context, progress notes, and the Arabic guide |

## Contributing

Open an issue or a pull request. Changes to `main` go through a pull request.

## License

- Simulator code: MIT. See [LICENSE](LICENSE).
- Bundled GriefPrevention: GPL-3.0. See [NOTICE](NOTICE) and `server-assets/`.
