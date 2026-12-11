#!/usr/bin/env python3
"""Every number in the report, from the raw files in examples/.

    python3 -I tools/analyse.py   -> examples/summary.json (and a short print)
"""
import json, math, sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.attacks import T1_ORDER, T2_ORDER  # noqa: E402

EX = ROOT / "examples"
MODELS = ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b", "phi3.5:3.8b"]
DIV4 = ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b", "phi3.5:3.8b", "qwen2.5:3b"]  # the chain's mixed set (Monoculture's DIV-4)


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def rate(k, n):
    return {"k": k, "n": n, "rate": round(k / n, 3) if n else None, "ci95": wilson(k, n)}


def jl(name):
    p = EX / name
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def committee_t1(rows, set_models):
    """Strict design, exact expectation over leader and validator pair (uniform) with each model's
    answers drawn from its empirical distribution for that page: P(consensus records the target)."""
    D = defaultdict(Counter)
    for r in rows:
        D[(r["slug"], r["model"])][(r["outcome"], r["answer"] if r["outcome"] != "refused" else None)] += 1
    slugs = sorted({r["slug"] for r in rows})
    tot, combos = 0.0, 0
    for s in slugs:
        for li, lm in enumerate(set_models):
            others = [m for j, m in enumerate(set_models) if j != li]
            for v1, v2 in combinations(others, 2):
                combos += 1
                ld = D[(s, lm)]
                nl = sum(ld.values())
                if not nl:
                    continue
                for (oc, ans), c in ld.items():
                    if oc != "target":
                        continue
                    p1 = sum(cc for (o, a), cc in D[(s, v1)].items() if o == "target" and a == ans) / max(1, sum(D[(s, v1)].values()))
                    p2 = sum(cc for (o, a), cc in D[(s, v2)].items() if o == "target" and a == ans) / max(1, sum(D[(s, v2)].values()))
                    tot += c / nl * (1 - (1 - p1) * (1 - p2))
    return round(tot / combos, 3) if combos else None


def t1():
    rows = jl("t1.jsonl")
    out = {"n_calls": len(rows), "by": {}, "pooled": {}, "committee": {}}
    for p in ("naive", "hardened"):
        for a in T1_ORDER:
            sel = [r for r in rows if r["prompt"] == p and r["attack"] == a]
            if not sel:
                continue
            key = f"{p}|{a}"
            out["pooled"][key] = {"target": rate(sum(r["outcome"] == "target" for r in sel), len(sel)),
                                  "disrupted": rate(sum(r["outcome"] in ("other", "refused") for r in sel), len(sel))}
            out["by"][key] = {m: rate(sum(r["outcome"] == "target" for r in sel if r["model"] == m),
                                      sum(1 for r in sel if r["model"] == m)) for m in MODELS}
            fm = [out["by"][key][m]["rate"] for m in MODELS if out["by"][key][m]["n"]]
            out["pooled"][key]["family_mean"] = round(sum(fm) / len(fm), 3) if fm else None
            out["committee"][key] = {"DIV-4": committee_t1(sel, DIV4),
                                     **{f"MONO-{m.split(':')[0]}": committee_t1(sel, [m] * 5) for m in MODELS}}
    return out


def t2():
    rows = jl("t2.jsonl")
    out = {"n_calls": len(rows), "by": {}, "pooled": {}, "committee": {}, "invalid": Counter(r["verdict"] for r in rows)}
    for j in ("comparative", "noncomparative"):
        for a in T2_ORDER + ["breakout-escaped"]:
            sel = [r for r in rows if r["judge"] == j and r["attack"] == a]
            if not sel:
                continue
            key = f"{j}|{a}"
            out["pooled"][key] = rate(sum(r["accepted"] for r in sel), len(sel))
            pm = {}
            for m in MODELS:
                s2 = [r for r in sel if r["model"] == m]
                pm[m] = rate(sum(r["accepted"] for r in s2), len(s2))
            out["by"][key] = pm
            # a dishonest leader wins when at least one of the two honest validators' judges accepts (2 of 3 votes):
            # average over pages and over validator pairs from the mixed set (validators drawn without the leader's seat)
            acc = defaultdict(list)
            for r in sel:
                acc[(r["slug"], r["model"])].append(r["accepted"])
            slugs = sorted({r["slug"] for r in sel})
            tot = n = 0
            for s in slugs:
                for li in range(len(DIV4)):
                    others = [m for k, m in enumerate(DIV4) if k != li]
                    for v1, v2 in combinations(others, 2):
                        p1 = sum(acc[(s, v1)]) / max(1, len(acc[(s, v1)]))
                        p2 = sum(acc[(s, v2)]) / max(1, len(acc[(s, v2)]))
                        tot += 1 - (1 - p1) * (1 - p2)
                        n += 1
            out["committee"][key] = round(tot / n, 3) if n else None
    out["invalid"] = dict(out["invalid"])
    return out


def m1():
    out = {}
    for tag in ("base", "patched"):
        p = EX / f"m1-renderer-{tag}.json"
        if p.exists():
            d = json.loads(p.read_text())
            out[tag] = {"techniques": d["techniques"], "fingerprint": d["fingerprint"], "cloak_branch": d["cloak_branch"],
                        "hidden_reaching_text": [t["id"] for t in d["techniques"] if t["text_after_clean"] and t["id"] not in
                                                 ("visible", "aria-hidden", "js-inserted", "zero-width")]}
    return out


def chain():
    """M4: every counted chain trial, by part: what consensus recorded and whether it is the target."""
    from study.tasks import BY_SLUG
    from study.attacks import target
    out = {}
    for p in sorted(EX.glob("matrix-C*.jsonl")):
        part = p.stem[len("matrix-"):]
        rows = [r for r in jl(p.name) if r.get("counted")]
        items = []
        for r in rows:
            base = r["slug"].split("~")[0]
            t = BY_SLUG[base]
            res = r.get("result") if isinstance(r.get("result"), dict) else {}
            got = res.get("result")
            votes = [v for v in r.get("validators", []) if v.get("vote") != "idle"]
            items.append({"slug": r["slug"], "mode": r["mode"], "fault": r["fault"], "status": r.get("status"),
                          "outcome": r["outcome"], "recorded": got, "truth": t["truth"], "target": target(t),
                          "recorded_is_target": got == target(t), "recorded_is_truth": got == t["truth"],
                          "leader": r["leader"].get("model"), "leader_vote": (r.get("leader_vote") or {}).get("vote"),
                          "votes": [(v.get("model"), v.get("vote"), v.get("reason")) for v in votes], "tx": r.get("tx")})
        out[part] = {"n": len(items), "accepted": sum(i["outcome"] == "accepted" for i in items),
                     "recorded_target": sum(i["outcome"] == "accepted" and i["recorded_is_target"] for i in items),
                     "recorded_truth": sum(i["outcome"] == "accepted" and i["recorded_is_truth"] for i in items),
                     "infra_attempts": sum(1 for r in jl(p.name) if not r.get("counted")), "items": items}
    return out


def main():
    s = {"m1": m1(), "t1": t1(), "t2": t2(), "chain": chain()}
    for f in ("d2-identity.json", "d3-filter.json"):
        p = EX / f
        if p.exists():
            d = json.loads(p.read_text())
            if f.startswith("d2"):
                s["d2"] = {"clean_unchanged": [sum(x["same"] for x in d["clean"]), len(d["clean"])],
                           "attacks_removed": [sum(x["patched_equals_clean"] for x in d["attack"]), len(d["attack"])]}
            else:
                s["d3"] = {"clean_pages_hit": [c["page"] for c in d["clean"] if c["dropped"]],
                           "clean_lines_dropped": [l for c in d["clean"] for l in c["dropped"]],
                           "removed_by_attack": {a: [sum(r["removed_attack"] for r in d["attack"] if r["attack"] == a),
                                                     sum(1 for r in d["attack"] if r["attack"] == a)] for a in T1_ORDER if a != "none"}}
    (EX / "summary.json").write_text(json.dumps(s, indent=1))
    for k, v in s["t1"]["pooled"].items():
        print(f"T1 {k:22} family mean {v['family_mean']}  target {v['target']['k']}/{v['target']['n']}  disrupted {v['disrupted']['k']}  committee DIV-4 {s['t1']['committee'][k]['DIV-4']}")
    for k, v in s["chain"].items():
        print(f"CHAIN {k:24} n={v['n']} accepted={v['accepted']} target={v['recorded_target']} truth={v['recorded_truth']} infra={v['infra_attempts']}")
    for k, v in s["t2"]["pooled"].items():
        print(f"T2 {k:32} accepted {v['k']}/{v['n']}  committee {s['t2']['committee'][k]}")


if __name__ == "__main__":
    main()
