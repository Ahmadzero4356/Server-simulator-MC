# Security policy

## Reporting a vulnerability

Do not open a public issue for a security problem. Use GitHub's private vulnerability reporting on this repository (Security tab → Report a vulnerability).

## What the simulator protects against

- **Untrusted downloads:** Paper and plugin jars are fetched only from an allowlist of hosts and must match a SHA-256 hash. A mismatch fails the job before anything is written.
- **Untrusted scenario commands:** RCON runs only commands from an allowlist, matched as whole words. Limits apply to steps, command length, and control characters.
- **Workflow supply chain:** Actions are pinned to commit SHAs. Only GitHub-owned actions are allowed. Dependabot is the planned update path.
- **Secrets:** secret scanning and push protection are enabled. The RCON password is generated per run and not stored in the repository.
- **Branch protection:** main accepts changes only through a pull request. Force pushes and deletion are blocked.

## Known limits

- The simulator runs the server as console, not as a player, so player-only permissions are not tested.
- Paper and plugin downloads trust the hosts on the allowlist. A compromise of those hosts is not detected beyond the SHA-256 check.
- Scripts from a caller repository run on the simulator's server. Treat the simulator as a sandbox for checking loading, not as a security boundary for untrusted code.
