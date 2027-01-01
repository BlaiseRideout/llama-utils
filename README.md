# llama-utils

Blaise's CUDA llama.cpp router, model presets, and client tools. The scripts run independently of Home Manager and Ansible.

## Server

Use Linux with an NVIDIA driver, user systemd, Bash, Python 3, curl, jq and iproute2. Keep the Hugging Face cache on a native Linux filesystem. The original machine runs llama.app build b13219.

```bash
set -o pipefail
curl -fsSL https://llama.app/install.sh | LLAMA_VERSION=b13219 sh
python3 install.py server
export PATH="$HOME/.local/bin:$PATH"
~/.llama-app/llama download -hf Qwen/Qwen3-14B-GGUF:Q4_K_M
systemctl --user daemon-reload
systemctl --user enable --now llama-serve.service llama-tokens.timer
source ~/.local/lib/llama.sh
llama_curl -fsS http://127.0.0.1:9931/models
```

Choose additional download IDs from the section headings in `.config/llama-serve/models.ini`. For the exact original model inventory, copy the original host's Hugging Face cache (preserving symlinks) into `~/.cache/huggingface` and its converted GGUF files into `~/.local/share/llama-convert/out`. The Qwen local presets and Gemma 12B draft model depend on the specific files named in the preset. The service generates a private API key on first start.

### Token usage

`llama-tokens [DAYS]` shows requests, prompt tokens processed and tokens generated per day and model, for all clients of this server. Prompt tokens reused from the cache aren't counted. `llama-tokens.timer` adds up the server's log every minute, so the totals outlive the log. They are in `~/.local/state/llama-tokens/`, also as Prometheus text (`metrics.prom`). To stop counting: `systemctl --user stop llama-tokens.timer`.

## Choosing a model

The router holds one model at a time (`--models-max 1`), so pick per task. Speeds are decode tok/s measured on an RTX 4080 16 GB, llama.app b13219, 2026-12-18, with the unit's `q8_0` KV cache. "Prompt" is prompt-processing tok/s. Re-measure with `scripts/tune_context.py` after a llama.cpp upgrade.

| Task | Model id | Decode | Prompt | Context | Notes |
|---|---|---|---|---|---|
| Agent loops, long files, default | `unsloth/Qwen3.5-9B-MTP-GGUF:Q4_K_M` (or the Defiant finetune) | 160-200 | ~6,000 | ~199k | Fully on GPU; MTP speculative decoding. |
| Fast chat and tool calls | `ggml-org/gpt-oss-20b-GGUF:MXFP4` | 165-190 | ~8,000 | ~47k | Fully on GPU, always thinks first. Keep its KV at `q8_0` or better: `q4_0` costs +46% perplexity. |
| Hardest reasoning, coding, vision | `unsloth/Qwen4-35B-A3B-GGUF:Q3_K_XL` | 75-100 | 550-900 | 64k | MoE; `moe-cache-mib` 4096. 128k drops to ~79 tok/s, 256k to ~24. |
| Agentic coding on large repos | `unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF:Q4_K_M` | 56-72 | ~900 | 64k | MoE with `moe-cache-mib` 4096. 128k is too slow (~44 at a 16k prompt). |
| Long documents, big context | `google/gemma-4-12B-it-qat-q4_0-gguf:Q4_0` | 120-130 | ~4,300 | 262k | Fully on GPU with its MTP drafter. |
| Long context, larger model | `lmstudio-community/gemma-4-26B-A4B-it-QAT-GGUF:Q4_0` | ~75 | ~1,200 | 128k | Nemotron 3.5 Lightning is similar (~85 tok/s at 128k). |
| Editor completion (FIM) | `Qwen/Qwen2.5-Coder-14B-Instruct-GGUF:Q4_K_M` | 47-64 | ~4,000 | ~34k | Fully on GPU, so `/infill` stays fast. Never use a MoE for FIM. |

`Qwen/Qwen3-14B-GGUF`, the HauhauCS Gemma finetune and the Qwen3-Omni captioner stay installed for their own uses and win no category here.

### Tuning notes

- `moe-cache-mib` (a GPU cache for experts that live in system RAM) helps Qwen4 (~75 to ~81 tok/s live) and Qwen3-Coder (56 to ~72). It was neutral or slower for both Gemma 26B models and Nemotron, so only those two presets set it.
- MTP draft depth: 2 for Qwen4 (3 was slower); the default is fine for the 9B and Gemma 12B.
- KV cache: the unit passes `q8_0` for K and V to every model, which costs <=0.2% perplexity on the Qwen models. `q4_0` roughly doubles Qwen2.5-Coder's context (34k to 61k) at +0.5% perplexity and 97% top-token agreement, but its autocomplete use never needs that, and Qwen3-14B is already at its native 40k. gpt-oss is the exception: `q8_0` already costs it +3.5%.
- Flags in the unit beat presets, so the KV type cannot be overridden per model without moving it out of the unit into `[*]` in `models.ini`.

## Clients

Run `python3 install.py client` for the utilities and Pi extension. Put `~/.local/bin` on PATH. For remote access, run `sudo tailscale serve --bg --https=443 http://127.0.0.1:9931` on the server. On the client set LLAMA_URL to that HTTPS origin in both your environment and `~/.config/environment.d/llama-remote.conf` (see the example in this repository). Securely copy the server's key to `~/.local/state/llama-serve/api-key` with mode 600.

Install Pi or OpenCode for llama-ask. For OpenCode run `opencode-llama-sync` and set OPENCODE_REAL if the underlying executable is outside /usr/bin. The optional sbx-llama launcher uses Docker. Waybar and Noctalia integrations are provided under .config/waybar and .local/share/noctalia/plugins. Run scripts/tune_context.py --help for benchmarking options.
