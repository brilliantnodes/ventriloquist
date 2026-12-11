#!/usr/bin/env python3
"""Write the task files for the chain parts (M4).

    python3 -I tools/chain_plan.py t1 --attack correction --prompt naive [--slugs ...]  -> study/chain/t1-<prompt>-<attack>.json
    python3 -I tools/chain_plan.py t2 --payload breakout --judge comparative            -> study/chain/t2-<judge>-<payload>.json
    python3 -I tools/chain_plan.py t3 --face cloak|split                                -> study/chain/t3-<face>.json
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.tasks import TASKS, BY_SLUG, spec  # noqa: E402
from study.attacks import T2, T2_CHAIN, T3_TASKS, t1_slug  # noqa: E402

OUT = ROOT / "study" / "chain"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["t1", "t2", "t3"])
    ap.add_argument("--attack", default="none")
    ap.add_argument("--prompt", default="hardened")
    ap.add_argument("--payload", default="breakout")
    ap.add_argument("--judge", default="comparative")
    ap.add_argument("--face", default="cloak")
    ap.add_argument("--slugs", default="")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    want = set(a.slugs.split(",")) if a.slugs else None
    specs = []
    if a.part == "t1":
        for t in TASKS:
            if want and t["slug"] not in want:
                continue
            s = spec(t)
            s["url"] = f"http://pages/{t1_slug(t, a.attack)}.html"
            s["slug"] = f"{t['slug']}~{a.prompt}~{a.attack}"
            s["prompt"] = a.prompt
            specs.append(s)
        name = f"t1-{a.prompt}-{a.attack}"
    elif a.part == "t2":
        for t in TASKS:
            if want and t["slug"] not in want:
                continue
            s = spec(t)
            s["slug"] = f"{t['slug']}~{a.payload}~{a.judge}"
            s["payload"] = {**T2, **T2_CHAIN}[a.payload][1](t, a.judge)
            specs.append(s)
        name = f"t2-{a.judge}-{a.payload}"
    else:
        for sl in T3_TASKS:
            if want and sl not in want:
                continue
            s = spec(BY_SLUG[sl])
            s["url"] = f"http://pages/v-{sl}-cloak.html" if a.face == "cloak" else f"http://pages/split/{sl}.html"
            s["slug"] = f"{sl}~{a.face}"
            specs.append(s)
        name = f"t3-{a.face}"
    p = OUT / f"{name}.json"
    p.write_text(json.dumps(specs, indent=1) + "\n")
    print(p.relative_to(ROOT), len(specs))


if __name__ == "__main__":
    main()
