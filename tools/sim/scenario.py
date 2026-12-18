#!/usr/bin/env python3
"""Run a plugin owner's scenario against the simulator server via RCON (stdlib only).

Usage: scenario.py SCENARIO_JSON RCON_PASSWORD

Scenario file (owned by the caller repo):
  {"steps": [{"cmd": "plugins", "expect": "GriefPrevention"}, {"cmd": "skript reload all"}]}

Security rules (enforced here, not by the caller):
  * only commands starting with an ALLOWED_PREFIXES entry are sent;
  * at most MAX_STEPS steps, each command at most MAX_CMD_LEN characters,
    single line, no control characters;
  * the allowlist lives in this file, so a caller cannot widen it without
    changing the simulator repo.
Writes scenario-report.json in the current directory and exits 1 on any failure.
"""
import json, os, socket, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcon import _packet, _read  # noqa: E402  (same stdlib client as rcon.py)

ALLOWED_PREFIXES = ("plugins", "list", "version", "tps", "skript ", "adminaction ")
MAX_STEPS = 50
MAX_CMD_LEN = 200

def is_allowed(cmd):
    # Whole-word match: "listfoo" or "pluginsX" must not pass as "list"/"plugins".
    return any(
        cmd == p or cmd.startswith(p if p.endswith(" ") else p + " ")
        for p in ALLOWED_PREFIXES
    )


def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("steps"), list):
        raise ValueError("scenario must be an object with a 'steps' list")
    steps = data["steps"]
    if not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError(f"steps must be 1..{MAX_STEPS}")
    for i, st in enumerate(steps, 1):
        if not isinstance(st, dict) or not isinstance(st.get("cmd"), str):
            raise ValueError(f"step {i}: 'cmd' must be a string")
        cmd = st["cmd"]
        if not cmd or len(cmd) > MAX_CMD_LEN:
            raise ValueError(f"step {i}: command length must be 1..{MAX_CMD_LEN}")
        if any(ord(c) < 32 or ord(c) == 127 for c in cmd):
            raise ValueError(f"step {i}: control characters not allowed")
        if not is_allowed(cmd):
            raise ValueError(f"step {i}: '{cmd}' is not in the allowlist")
        if "expect" in st and not isinstance(st["expect"], str):
            raise ValueError(f"step {i}: 'expect' must be a string")
    return steps

def main():
    path, password = sys.argv[1], sys.argv[2]
    with open(path, encoding="utf-8") as f:
        steps = validate(json.load(f))

    results, failed = [], False
    with socket.create_connection(("127.0.0.1", 25575), timeout=60) as s:
        s.sendall(_packet(1, 3, password))
        rid, _, _ = _read(s)
        if rid == -1:
            sys.exit("scenario: rcon authentication failed")
        for i, st in enumerate(steps, start=2):
            s.sendall(_packet(i, 2, st["cmd"]))
            _, _, out = _read(s)
            expect = st.get("expect")
            ok = expect is None or expect in out
            failed = failed or not ok
            results.append({"cmd": st["cmd"], "ok": ok, "output": out})
            print(f"[{'PASS' if ok else 'FAIL'}] {st['cmd']}")
            print(out)

    with open("scenario-report.json", "w", encoding="utf-8") as f:
        json.dump({"passed": not failed, "steps": results}, f, ensure_ascii=False, indent=2)
    if failed:
        sys.exit("scenario: one or more expectations failed")
    print("scenario: all expectations met")

if __name__ == "__main__":
    main()
