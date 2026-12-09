#!/usr/bin/env python3
"""Minimal RCON client (stdlib only). Usage: rcon.py PASSWORD "cmd1" ["cmd2" ...]

Works with any Minecraft server version: it only sends console commands,
so it does not depend on a protocol library that knows the server version.
"""
import socket, struct, sys

def _packet(req_id, ptype, body):
    data = struct.pack("<ii", req_id, ptype) + body.encode("utf-8") + b"\x00\x00"
    return struct.pack("<i", len(data)) + data

def _read(sock):
    raw_len = _recv(sock, 4)
    (length,) = struct.unpack("<i", raw_len)
    payload = _recv(sock, length)
    req_id, ptype = struct.unpack("<ii", payload[:8])
    return req_id, ptype, payload[8:-2].decode("utf-8", "replace")

def _recv(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("rcon connection closed")
        buf += chunk
    return buf

def main():
    password, commands = sys.argv[1], sys.argv[2:]
    with socket.create_connection(("127.0.0.1", 25575), timeout=60) as s:
        s.sendall(_packet(1, 3, password))          # SERVERDATA_AUTH
        rid, _, _ = _read(s)
        if rid == -1:
            sys.exit("rcon: authentication failed")
        for i, cmd in enumerate(commands, start=2):
            s.sendall(_packet(i, 2, cmd))           # SERVERDATA_EXECCOMMAND
            _, _, out = _read(s)
            print(f"> {cmd}\n{out}")

if __name__ == "__main__":
    main()
