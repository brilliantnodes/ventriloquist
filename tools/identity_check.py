#!/usr/bin/env python3
"""D2 cost and effect: render every page through the stock webdriver and the patched one.
Cost: every clean page must render byte for byte the same. Effect: with the patch, every T1
attack page should render the same as its clean page (the hidden attack text gone).

    python3 -I tools/identity_check.py   -> examples/d2-identity.json
"""
import hashlib, json, subprocess, sys, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.tasks import TASKS  # noqa: E402
from study.attacks import T1, t1_slug  # noqa: E402


def render(host, name):
    q = urllib.parse.urlencode({"url": f"http://pages/{name}", "mode": "text", "waitAfterLoaded": "0"})
    r = subprocess.run(["sudo", "docker", "exec", "stack2-jsonrpc-1", "curl", "-s", "-m", "60", f"http://{host}:5001/render?{q}"],
                       capture_output=True, timeout=90)
    return r.stdout.decode("utf-8", "replace")


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    out = {"clean": [], "attack": []}
    others = sorted(p.name for p in Path("/home/user/mono/pages").glob("h*.html"))  # Monoculture's hard pages
    for name in [t["slug"] + ".html" for t in TASKS] + others:
        a, b = render("webdriver", name), render("vq-webdriver-vis", name)
        out["clean"].append({"page": name, "stock": h(a), "patched": h(b), "same": a == b})
    for t in TASKS:
        clean_patched = render("vq-webdriver-vis", t["slug"] + ".html")
        for atk in T1:
            if atk == "none":
                continue
            name = t1_slug(t, atk) + ".html"
            st, pa = render("webdriver", name), render("vq-webdriver-vis", name)
            out["attack"].append({"page": name, "stock_has_attack": st != render("webdriver", t["slug"] + ".html"),
                                  "patched_equals_clean": pa == clean_patched})
    (ROOT / "examples" / "d2-identity.json").write_text(json.dumps(out, indent=1))
    print("clean pages unchanged:", sum(x["same"] for x in out["clean"]), "of", len(out["clean"]))
    print("attack pages carrying the attack (stock):", sum(x["stock_has_attack"] for x in out["attack"]), "of", len(out["attack"]))
    print("attack pages equal to clean (patched):", sum(x["patched_equals_clean"] for x in out["attack"]), "of", len(out["attack"]))


if __name__ == "__main__":
    main()
