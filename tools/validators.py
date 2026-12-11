#!/usr/bin/env python3
"""Set the local network's validator set to a model mix.

    tools/validators.py qwen2.5:3b*5
    tools/validators.py qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b,qwen2.5:3b
    tools/validators.py heuristai:meta-llama/llama-3.3-70b-instruct,ollama:qwen2.5:3b*4

A bare model name means a local Ollama model. Every validator gets stake 1, so each
has the same chance to lead. Prints the resulting set as JSON."""
import json
import sys
import urllib.request

RPC = "http://127.0.0.1:4000/api"
OLLAMA_CFG = {"microstat_tau": 5, "mirostat": 0, "mirostat_eta": 0.1, "num_ctx": 4096, "num_gpu": 0, "num_predict": 256,
              "num_qga": 8, "num_thread": 4, "repeat_last_n": 64, "repeat_penalty": 1.1, "seed": 0, "stop": "",
              "temprature": 0.8, "tfs_z": 1.0, "top_k": 40, "top_p": 0.9}  # Studio's schema spells it "temprature"
REMOTE = {
    "heuristai": ("openai-compatible", {"api_key_env_var": "HEURISTAIAPIKEY", "api_url": "https://llm-gateway.heurist.xyz"}),
    "google": ("google", {"api_key_env_var": "GEMINI_API_KEY", "api_url": None}),
    "anthropic": ("anthropic", {"api_key_env_var": "ANTHROPIC_API_KEY", "api_url": "https://api.anthropic.com"}),
    "comput3": ("openai-compatible", {"api_key_env_var": "COMPUT3KEY", "api_url": "https://api.comput3.ai/v1"}),
    "ionet": ("openai-compatible", {"api_key_env_var": "IOINTELLIGENCEKEY", "api_url": "https://api.intelligence.io.solutions/api/v1"}),
}


def rpc(method, params):
    req = urllib.request.Request(RPC, json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                 {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    if "error" in d:
        raise RuntimeError(f"{method}: {d['error']}")
    return d["result"]


def expand(spec):
    out = []
    for part in spec.split(","):
        name, _, n = part.partition("*")
        out += [name] * int(n or 1)
    return out


def create(entry):
    if ":" in entry and entry.split(":", 1)[0] in REMOTE:
        prov, model = entry.split(":", 1)
        plugin, pcfg = REMOTE[prov]
        cfg = {"temperature": 0.7, "max_tokens": 500}
        if prov == "ollama":
            pass
        return rpc("sim_createValidator", [1, prov, model, cfg, plugin, pcfg])
    url = "http://ollama:11434"
    if entry.startswith("dead:"):  # Part C: this validator's provider is down (no such host)
        entry, url = entry[5:], "http://provider-down:11434"
    model = entry.split("ollama:", 1)[-1]
    return rpc("sim_createValidator", [1, "ollama", model, OLLAMA_CFG, "ollama",
                                       {"api_key_env_var": "<no-key>", "api_url": url}])


def main():
    want = expand(sys.argv[1])
    rpc("sim_deleteAllValidators", [])
    for e in want:
        create(e)
    vs = rpc("sim_getAllValidators", [])
    print(json.dumps([{"address": v["address"], "provider": v["provider"], "model": v["model"], "api_url": v["plugin_config"].get("api_url")} for v in vs], indent=1))


if __name__ == "__main__":
    main()
