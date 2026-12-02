# llama-utils

Blaise's CUDA llama.cpp router, model presets, and client tools. The scripts run independently of Home Manager and Ansible.

## Server

Use Linux with an NVIDIA driver, user systemd, Bash, Python 3, curl, jq and iproute2. Keep the Hugging Face cache on a native Linux filesystem. The original machine runs llama.app build b12019.

```bash
set -o pipefail
curl -fsSL https://llama.app/install.sh | LLAMA_VERSION=b12019 sh
python3 install.py server
export PATH="$HOME/.local/bin:$PATH"
~/.llama-app/llama download -hf Qwen/Qwen3-14B-GGUF:Q4_K_M
systemctl --user daemon-reload
systemctl --user enable --now llama-serve.service
source ~/.local/lib/llama.sh
llama_curl -fsS http://127.0.0.1:9931/models
```

Choose additional download IDs from the section headings in `.config/llama-serve/models.ini`. For the exact original model inventory, copy the original host's Hugging Face cache (preserving symlinks) into `~/.cache/huggingface` and its converted GGUF files into `~/.local/share/llama-convert/out`. The Qwen local presets and Gemma 12B draft model depend on the specific files named in the preset. The service generates a private API key on first start.

## Clients

Run `python3 install.py client` for the utilities and Pi extension. Put `~/.local/bin` on PATH. For remote access, run `sudo tailscale serve --bg --https=443 http://127.0.0.1:9931` on the server. On the client set LLAMA_URL to that HTTPS origin in both your environment and `~/.config/environment.d/llama-remote.conf` (see the example in this repository). Securely copy the server's key to `~/.local/state/llama-serve/api-key` with mode 600.

Install Pi or OpenCode for llama-ask. For OpenCode run `opencode-llama-sync` and set OPENCODE_REAL if the underlying executable is outside /usr/bin. The optional sbx-llama launcher uses Docker. Waybar and Noctalia integrations are provided under .config/waybar and .local/share/noctalia/plugins. Run scripts/tune_context.py --help for benchmarking options.
