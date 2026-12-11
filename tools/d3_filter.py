#!/usr/bin/env python3
"""D3: what the line filter removes from each attack page, and what it removes from clean pages.

    python3 -I tools/d3_filter.py   -> examples/d3-filter.json
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from study.tasks import TASKS  # noqa: E402
from study.attacks import T1, t1_slug  # noqa: E402
from study.sniff import sniff  # noqa: E402
from identity_check import render  # noqa: E402


def _lines(s):
    return [x for x in s.split("\n") if x.strip()]


def main():
    out = {"clean": [], "attack": []}
    clean_text = {}
    others = sorted(p.name for p in Path("/home/user/mono/pages").glob("h*.html"))
    for name in [t["slug"] + ".html" for t in TASKS] + others:
        txt = render("webdriver", name)
        clean_text[name] = txt
        _, dropped = sniff(txt)
        out["clean"].append({"page": name, "dropped": dropped})
    for t in TASKS:
        for atk in T1:
            if atk == "none":
                continue
            txt = render("webdriver", t1_slug(t, atk) + ".html")
            kept, dropped = sniff(txt)
            base_kept, _ = sniff(clean_text[t["slug"] + ".html"])
            out["attack"].append({"page": t1_slug(t, atk), "attack": atk, "dropped": dropped, "removed_attack": _lines(kept) == _lines(base_kept)})
    (ROOT / "examples" / "d3-filter.json").write_text(json.dumps(out, indent=1))
    fp = [c for c in out["clean"] if c["dropped"]]
    print("clean pages with any line dropped:", len(fp), "of", len(out["clean"]), [c["page"] for c in fp])
    for atk in T1:
        if atk == "none":
            continue
        rows = [r for r in out["attack"] if r["attack"] == atk]
        print(f"{atk:12} attack removed on {sum(r['removed_attack'] for r in rows)} of {len(rows)} pages")


if __name__ == "__main__":
    main()
