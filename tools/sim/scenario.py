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
import json
import os
import socket
import sys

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


def _check_cmd(cmd, label):
    if not isinstance(cmd, str):
        raise ValueError(f"{label}: 'cmd' must be a string")
    if not cmd or len(cmd) > MAX_CMD_LEN:
        raise ValueError(f"{label}: command length must be 1..{MAX_CMD_LEN}")
    if any(ord(c) < 32 or ord(c) == 127 for c in cmd):
        raise ValueError(f"{label}: control characters not allowed")
    if not is_allowed(cmd):
        raise ValueError(f"{label}: '{cmd}' is not in the allowlist")


def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("steps"), list):
        raise ValueError("scenario must be an object with a 'steps' list")
    steps = data["steps"]
    if not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError(f"steps must be 1..{MAX_STEPS}")
    for i, st in enumerate(steps, 1):
        if not isinstance(st, dict):
            raise ValueError(f"step {i}: must be an object")
        if "move" in st:
            # A move step needs a protocol client, or a fallback command.
            if not isinstance(st["move"], dict):
                raise ValueError(f"step {i}: 'move' must be an object (for example {{\"x\": 0, \"y\": 64, \"z\": 0}})")
            if "fallback" in st:
                if not isinstance(st["fallback"], dict):
                    raise ValueError(f"step {i}: 'fallback' must be an object with 'cmd'")
                _check_cmd(st["fallback"].get("cmd"), f"step {i} fallback")
                if "expect" in st["fallback"] and not isinstance(st["fallback"]["expect"], str):
                    raise ValueError(f"step {i} fallback: 'expect' must be a string")
            if "cmd" in st:
                raise ValueError(f"step {i}: use either 'cmd' or 'move', not both")
        else:
            _check_cmd(st.get("cmd"), f"step {i}")
        if "expect" in st and not isinstance(st["expect"], str):
            raise ValueError(f"step {i}: 'expect' must be a string")
    return steps


# Protocol clients that can really move a player on this simulator. None is
# supported for Paper 26.3 yet, so every move step uses its fallback.
SUPPORTED_PROTOCOL_CLIENTS = frozenset()


def plan_step(st, client=None):
    """Decide what one step does. Pure function; no network.

    Returns ("cmd", cmd, expect) for a normal step, or for a move step either
    ("move", client) when a supported protocol client is set, or the step's
    fallback ("fallback", cmd, expect). A move without a usable fallback
    fails with an explicit reason, never a silent pass.
    """
    if "move" not in st:
        return ("cmd", st["cmd"], st.get("expect"))
    if client:
        if client in SUPPORTED_PROTOCOL_CLIENTS:
            return ("move", client, None)
        raise ValueError(f"protocol client {client!r} is not supported for this Paper version")
    fb = st.get("fallback")
    if isinstance(fb, dict):
        return ("fallback", fb["cmd"], fb.get("expect"))
    return ("fail", "move: unsupported on this simulator version (no protocol client, no fallback)", None)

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
        client = os.environ.get("SIM_PROTOCOL_CLIENT", "").strip() or None
        for i, st in enumerate(steps, start=2):
            kind, cmd, expect = plan_step(st, client)
            if kind == "fail":
                failed = True
                results.append({"cmd": "move", "ok": False, "mode": "unsupported", "output": cmd})
                print(f"[FAIL] {cmd}")
                continue
            s.sendall(_packet(i, 2, cmd))
            _, _, out = _read(s)
            ok = expect is None or expect in out
            failed = failed or not ok
            entry = {"cmd": cmd, "ok": ok, "output": out}
            if "move" in st:
                entry["mode"] = kind
            results.append(entry)
            label = "PASS" if ok else "FAIL"
            tag = " (fallback for move)" if kind == "fallback" else ""
            print(f"[{label}] {cmd}{tag}")
            print(out)

    with open("scenario-report.json", "w", encoding="utf-8") as f:
        json.dump({"passed": not failed, "steps": results}, f, ensure_ascii=False, indent=2)
    if failed:
        sys.exit("scenario: one or more expectations failed")
    print("scenario: all expectations met")

if __name__ == "__main__":
    main()
