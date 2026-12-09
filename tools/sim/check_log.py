#!/usr/bin/env python3
"""يفحص server.log بحثاً عن استثناءات (Exception / Caused by) تخص Skript.

الاستخدام (من جذر المستودع):
    python3 tools/sim/check_log.py server/server.log

يُعتبر السطر مرتبطاً بـ Skript إذا ذُكر "skript" في سطر الرسالة الذي قبله
أو في تتبع المكدس (stack trace) الذي يليه. يخرج بالكود 1 عند وجود أي منها.
"""
import re
import sys
from pathlib import Path

ENTRY_START = re.compile(r"^\[\d{2}:\d{2}:\d{2}")
TRIGGER = re.compile(r"Exception|Caused by")
AFTER = 40  # عدد أسطر تتبع المكدس التي نفحصها بعد السطر
BEFORE = 10  # أقصى عدد أسطر نرجع إليها لإيجاد بداية الرسالة


def block_for(lines, i):
    start = i
    for j in range(i - 1, max(-1, i - BEFORE - 1), -1):
        start = j
        if ENTRY_START.match(lines[j]):
            break
    end = i + 1
    while end < len(lines) and end - i <= AFTER and not ENTRY_START.match(lines[end]):
        end += 1
    return lines[start:end]


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "server/server.log")
    if not path.exists():
        print(f"no log at {path}; nothing to check")
        return 0

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    triggers = [i for i, line in enumerate(lines) if TRIGGER.search(line)]
    flagged = []
    for i in triggers:
        block = block_for(lines, i)
        if any("skript" in line.lower() for line in block):
            flagged.append((i + 1, block))

    print(f"Exception / Caused-by lines in log: {len(triggers)}")
    print(f"  of which mention Skript: {len(flagged)}")
    for lineno, block in flagged:
        print(f"--- starting at log line {lineno}")
        print("\n".join(block[:25]))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
