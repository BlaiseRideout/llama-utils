#!/usr/bin/env python3
"""Install the tracked configuration into a user's home."""
import argparse
from pathlib import Path
import shutil

root = Path(__file__).resolve().parent
home = Path.home()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("role", choices=["server", "client"])
args = parser.parse_args()
paths = [*sorted((root / ".local/bin").iterdir()), root / ".local/lib/llama.sh",
         root / ".pi/agent/extensions/llama-current-model.ts"]
if args.role == "server":
    paths += [root / ".config/systemd/user/llama-serve.service",
              root / ".config/systemd/user/llama-tokens.service",
              root / ".config/systemd/user/llama-tokens.timer",
              root / ".config/llama-serve/models.ini"]
for src in paths:
    dst = home / src.relative_to(root)
    data = src.read_bytes()
    if dst.is_file() and dst.read_bytes() == data:
        continue
    if dst.exists() or dst.is_symlink():
        raise SystemExit(f"Existing file differs: {dst}. Move it aside or merge it before retrying.")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    shutil.copymode(src, dst)
