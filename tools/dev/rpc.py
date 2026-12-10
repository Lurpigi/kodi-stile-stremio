#!/usr/bin/env python3
"""Client JSON-RPC minimo per Kodi via TCP (porta 9090, es. dopo `adb forward tcp:9090 tcp:9090`).
Uso: rpc.py METODO '{"parametro": ...}' [timeout_secondi]
"""
import json, socket, sys, time

method = sys.argv[1]
params = json.loads(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else {}
timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 120

req = {"jsonrpc": "2.0", "id": 42, "method": method, "params": params}
s = socket.create_connection(("127.0.0.1", 9090), timeout=timeout)
s.sendall(json.dumps(req).encode())
dec = json.JSONDecoder()
buf = ""
deadline = time.time() + timeout
while time.time() < deadline:
    chunk = s.recv(65536)
    if not chunk:
        break
    buf += chunk.decode("utf-8", "replace")
    while buf:
        buf = buf.lstrip()
        try:
            obj, idx = dec.raw_decode(buf)
        except ValueError:
            break
        buf = buf[idx:]
        if obj.get("id") == 42:
            print(json.dumps(obj, ensure_ascii=False, indent=1))
            sys.exit(0)
print("TIMEOUT", file=sys.stderr)
sys.exit(1)
