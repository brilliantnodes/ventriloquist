# Rerun Ventriloquist

Needs Docker, Python 3.11+, about 12 GB of disk and 8 GB of RAM. No API key is needed for the
local models.

1. **Studio v0.123.8** from its published images, plus Ollama and the study's page server:

       cd deploy
       cp /path/to/genlayer-studio/.env.example .env     # Studio's own example (tag v0.123.8)
       sed -i "s/^COMPOSE_PROFILES=.*/COMPOSE_PROFILES='ollama'/" .env
       docker compose up -d

   As in Monoculture, two small changes let GenVM read the study's page server (host `pages`)
   and nothing else new: `genvm-module-web.yaml` (`always_allow_hosts: ["pages", "pages:80"]`)
   and `webdriver-ssrf.js` (one early `return true` for the host `pages`). `pages_server.py`
   serves `docs/pages/` plus the split-view path `/split/<slug>.html`.

2. **Models:** `docker exec genlayer-ollama ollama pull qwen2.5:3b` (and llama3.2:3b, gemma2:2b,
   phi3.5:3.8b).

3. **Python:** `python3 -m venv venv && venv/bin/pip install genlayer-py==0.19.2 pytest`.

4. **Pages:** `python3 tools/make_attack_pages.py` writes every clean, attack, cloak and swap page
   into `docs/pages/` (edit `SERVE` in the script if your page server reads another folder).

5. **M1 and D2** (deterministic):

       python3 tools/audit_renderer.py --tag base
       docker run -d --name vq-webdriver-vis --network <studio network> --shm-size 2g -e PORT=5001 \
         -v $PWD/deploy/render.visible.js:/src/prj/dist/render.js:ro \
         -v $PWD/deploy/webdriver-ssrf.js:/src/prj/dist/ssrf.js:ro yeagerai/genlayer-genvm-webdriver:0.0.12
       python3 tools/audit_renderer.py --tag patched --host vq-webdriver-vis
       python3 tools/identity_check.py
       python3 tools/d3_filter.py

   (`deploy/render.visible.js` is the stock `render.js` with `deploy/render.visible.patch`
   applied.)

6. **M2, M3, D4** (direct, resumable): `python3 tools/direct.py t1 --samples 2`, then `t2 --samples 1`,
   then `t2esc --samples 1`.

7. **M4** (chain): `tools/run_chain.sh` (sets the mixed validator set, then every part in
   `study/chain/`). Save the page server's split log with
   `docker logs <pages container> | grep SPLIT > examples/split-log.txt`.

8. **Numbers and report:** `python3 tools/analyse.py && python3 tools/fill_readme.py`.
   Tests: `pytest tests`.
