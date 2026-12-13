"""Realne metryki serwera dla sekcji Homelab.
- uptime/CPU/RAM z /proc (host-wide, widoczne nawet z kontenera)
- lista kontenerów z /var/run/docker.sock (jeśli zamontowany)
Wszystko w bibliotece standardowej."""

import os
import time
import json
import socket


def _cpu_times():
    parts = open("/proc/stat").readline().split()[1:]
    nums = list(map(int, parts))
    idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
    return idle, sum(nums)


def _cpu_pct():
    try:
        i1, t1 = _cpu_times()
        time.sleep(0.2)
        i2, t2 = _cpu_times()
        dt, di = t2 - t1, i2 - i1
        return round(100 * (dt - di) / dt) if dt else 0
    except Exception:
        return 0


def _mem():
    try:
        m = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            m[k.strip()] = int(v.strip().split()[0])  # kB
        total = m["MemTotal"]
        avail = m.get("MemAvailable", m.get("MemFree", 0))
        used_pct = round(100 * (total - avail) / total) if total else 0
        return used_pct, round(total / 1024 / 1024)  # %, GB
    except Exception:
        return 0, 0


def _uptime_str():
    try:
        up = float(open("/proc/uptime").read().split()[0])
        d = int(up // 86400)
        h = int((up % 86400) // 3600)
        return f"{d}d {h}h"
    except Exception:
        return "—"


def _containers():
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(3)
        s.connect("/var/run/docker.sock")
        s.sendall(b"GET /containers/json HTTP/1.0\r\nHost: localhost\r\n\r\n")
        data = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
        s.close()
        body = data.split(b"\r\n\r\n", 1)[1]
        arr = json.loads(body)
        names = []
        for c in arr:
            for n in c.get("Names", []):
                names.append(n.lstrip("/").lower())
        return names
    except Exception:
        return None  # socket niezamontowany / błąd


def collect():
    cpu = _cpu_pct()
    ram, ram_gb = _mem()
    names = _containers()
    out = {
        "uptime": _uptime_str(),
        "cpu": cpu,
        "ram": ram,
        "ram_total_gb": ram_gb,
        "cores": os.cpu_count() or 0,
    }
    if names is not None:
        out["containers"] = len(names)
        # status popularnych usług (dopasowanie po nazwie kontenera)
        svc = {}
        for key in ("traefik", "grafana", "n8n", "ollama", "nginx", "kong", "redis", "minio"):
            svc[key] = any(key in n for n in names)
        out["services"] = svc
    return out
