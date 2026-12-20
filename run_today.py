#!/usr/bin/env python3
"""Bugünün (İstanbul saati) doğrulanmış içeriklerini üretir."""
import json, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

today = (datetime.now(timezone.utc) + timedelta(hours=3)).strftime("%Y-%m-%d")
items = [i for i in json.loads(Path("content.json").read_text(encoding="utf-8")) if i["tarih"] == today]
if not items:
    print("Bugün için içerik yok:", today); sys.exit(0)
for it in items:
    if not it.get("dogrulandi"):
        print("ATLANDI (doğrulanmadı):", it["id"]); continue
    subprocess.run([sys.executable, "cartoon.py" if it.get("sahneler") else "build_video.py", it["id"]], check=True)
