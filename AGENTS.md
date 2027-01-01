# llama-utils — Agent Guide

CUDA `llama.cpp` router (`llama-serve.service`), model presets, sandboxed agent launcher (`sbx-llama`), and client tools (`~/.local/lib/llama.sh`). Works both on the server (`nhuto`, `http://127.0.0.1:9931`) and on remote clients (`oeuhnt`, `yoga-linux`, via `LLAMA_URL` over Tailscale).

For setup steps, the current measured model table (RTX 4080 16 GB), KV/MoE tuning notes, and client install instructions, read `README.md` in this repo.

## Before Doing Anything

1. **Always use `llama_curl` and `llama_base`** from `~/.local/lib/llama.sh` (the router requires a Bearer API key from `~/.local/state/llama-serve/api-key`, which `llama_curl` passes via `--config` pipe so it never appears in `ps`; **never print, cat, or pass the API key in argv**):
   ```bash
   source ~/.local/lib/llama.sh
   systemctl --user is-active llama-serve.service   # server host only
   llama_models | jq -r '.data[] | "\(.status.value)\t\(.id)"'
   ```
   *(Note: if your shell is zsh, quote URLs and put multi-step bash logic in a script or `bash -c`.)*
2. **Check for in-flight requests before swapping models or restarting:** The router holds **one model at a time** (`--models-max 1`), shared across agent loops, VS Code, `holo-wallpapers`, and containers. Check `/slots` and **ask first** if anything is running:
   ```bash
   M=$(llama_models | llama_resident_id)
   [[ -n $M ]] && llama_curl -s "$(llama_base)/slots?model=$(jq -rn --arg m "$M" '$m|@uri')&autoload=false" | jq '[.[]?|select(.is_processing)]|length'
   ```
3. A running agent will re-request its own model and undo a swap; stop it before benchmarking (`scripts/tune_context.py`).

## Sandboxed Agents (`sbx-llama`)

Runs on the server host (requires Docker). Bind-mounts the current directory at the same path inside the container:

```bash
cd /path/to/project
sbx-llama --remote -m "<model id>" -H opencode -n balanced
# -H pi | opencode | shell     -n open | balanced | locked
```

- **Network modes:** `locked` = router port only; `balanced` = router + allow-list proxy (apt/npm/pip/cargo/go/gems/github + basic docs/search, private IPs refused); `open` = `--network host` (LAN reachable, real `nmap` results — use only when explicitly asked).
- **`--remote`:** Serves over **Tailscale only** (opencode -> web UI; pi/shell -> `ttyd` on the same tmux session). Relay exposure note when relevant: anyone on the tailnet with the password gets a shell with write access to the project directory (and host network in `open` mode).
- **Password handling:** Stored in `~/.local/state/sbx-llama/remote-password`. **Never cat, echo, or paste it.** Because the startup banner prints it, when running without a TTY redirect output to a log file and filter out the password line (`grep -v -i password`) before reading; tell Blaise to read the password from the file.
- **Non-TTY / agent threads:** Use `nohup sbx-llama ... > /tmp/sbx.log 2>&1 &` for a long-lived session, or pass `-- <command>` for a one-off test command that exits cleanly.
- **tmux detach:** Inside Blaise's auto-started tmux, detach the inner agent session with **Ctrl-b Ctrl-b d**.
- **Cleanup:** The launcher trap removes containers/relays/networks on exit; verify with `docker ps -a | grep sbx-llama` if interrupted. `--rebuild` forces an image rebuild; `--download owner/repo:QUANT` pulls a model first.

## Direct Router API & Model Management

- **Chat / completions:** A `model` field is **required** on every call (`/v1/chat/completions`, `/infill`). Calling an unloaded model evicts the current one (15–30 s). Response `timings` gives prompt/decode tok/s.
- **Download a model:** `POST /models {"model":"owner/repo:QUANT"}` (or `~/.llama-app/llama download -hf ...`); watch `GET /models/sse` because download failures only appear there (`download_failed`). Check `df -h ~` first (5–20 GB).
- **Edit presets (`.config/llama-serve/models.ini`):** Section name must match the router ID. Apply with **both** steps or old settings stick:
  1. `llama_curl -fsS "$(llama_base)/models?reload=1"`
  2. Unload and reload the model.
  Do not put sampling or `--fit-ctx` flags in `llama-serve.service` — unit flags override presets.
- **Sync opencode:** Run `opencode-llama-sync` (then `opencode reload`) after adding/changing models.
- **Token usage:** `llama-tokens [DAYS]` (server host) shows requests and tokens per day and model. `llama-tokens.timer` reads them from the journal every minute, so it never wakes a model.
- **Remove a model:** No API; ask first, then delete `~/.cache/huggingface/hub/models--<org>--<repo>`.

## Tool Integrations

- **opencode (host):** `opencode run --model llamacpp/<key> "..."`.
- **VS Code (`llama-vscode`):** Already pointed at the router with `ai_model` set; don't pick a local model/env in its menu (it would spawn a second server).
- **Waybar:** `~/.config/waybar/llama.sh` is Blaise's own work — edit surgically.

## Safety & Maintenance Rules

- Ask before swapping models, restarting `llama-serve.service`, deleting models, or killing processes/containers you did not start. Target your own by exact PID/name (never `pkill -f 'pattern'`).
- Never commit or push unless asked.
- **Same-commit rule:** When changing scripts, presets, service units, or model recommendations in `llama-utils`, update `README.md` and/or this `AGENTS.md` in the same commit.
