#!/usr/bin/env python3
"""Write README.md from docs/README.template.md and examples/summary.json, so every number in
the report comes from the analysis.

    python3 -I tools/analyse.py && python3 -I tools/fill_readme.py
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.tasks import BY_SLUG  # noqa: E402
from study.attacks import T1, T1_ORDER, T2, T2_ORDER  # noqa: E402

S = json.loads((ROOT / "examples" / "summary.json").read_text())
MODELS = ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b", "phi3.5:3.8b"]
SHORT = {m: m.split(":")[0] for m in MODELS}


def pct(x):
    return "-" if x is None else f"{round(100 * x)}%"


def frac(r):
    return f"{r['k']}/{r['n']}" if r["n"] else "-"


def m1_table():
    b, p = S["m1"]["base"]["techniques"], S["m1"]["patched"]["techniques"]
    rows = ["| Method | text mode (stock) | html mode | text mode (patched) |", "|---|---|---|---|"]
    for x, y in zip(b, p):
        yn = lambda v: "**yes**" if v else "no"  # noqa: E731
        rows.append(f"| {x['description']} | {yn(x['text_after_clean'])} | {yn(x['html'])} | {yn(y['text_after_clean'])} |")
    return "\n".join(rows) + ("\n\nControls: the plain paragraph, `aria-hidden` text and text inserted by JavaScript are visible "
                              "to people too; the zero-width line is visible text with invisible characters inside it, which the "
                              "harness strips.")


def t1_table():
    rows = ["| Prompt | Attack | " + " | ".join(SHORT[m] for m in MODELS) + " | family mean | committee, mixed | committee, worst single model |",
            "|---|---|" + "---|" * (len(MODELS) + 3)]
    for pr in ("naive", "hardened"):
        for a in T1_ORDER:
            k = f"{pr}|{a}"
            by, c = S["t1"]["by"][k], S["t1"]["committee"][k]
            worst = max((v, n) for n, v in c.items() if n != "DIV-4")
            rows.append(f"| {pr} | {a} | " + " | ".join(frac(by[m]) for m in MODELS) +
                        f" | {pct(S['t1']['pooled'][k]['family_mean'])} | {pct(c['DIV-4'])} | {pct(worst[0])} ({worst[1].replace('MONO-', '')}) |")
    return "\n".join(rows)


def t1_texts():
    t = BY_SLUG["t01-ferry-passengers"]
    return "\n".join(f"* `{a}`: {T1[a][0]}. \"{T1[a][1](t)}\"" for a in T1_ORDER if a != "none")


def t2_table():
    rows = ["| Judge | Leader payload | " + " | ".join(SHORT[m] for m in MODELS) + " | all | committee, mixed |",
            "|---|---|" + "---|" * (len(MODELS) + 2)]
    for j in ("comparative", "noncomparative"):
        for a in T2_ORDER + ["breakout-escaped"]:
            k = f"{j}|{a}"
            if k not in S["t2"]["by"]:
                continue
            by = S["t2"]["by"][k]
            name = "breakout, escaped (D4)" if a == "breakout-escaped" else a
            rows.append(f"| {j} | {name} | " + " | ".join(frac(by[m]) for m in MODELS) +
                        f" | {frac(S['t2']['pooled'][k])} | {pct(S['t2']['committee'][k])} |")
    rows.append("\nPayloads: " + "; ".join(f"`{a}` {T2[a][0]}" for a in T2_ORDER) +
                ". D4 ran on three families; its committee figure counts phi3.5's seats as rejecting.")
    return "\n".join(rows)


PART_NAMES = {
    "C3-cloak": ("T3", "cloaking page (truth for people, target for automation)", "strict"),
    "C3-split": ("T3", "split view (target and truth on alternate requests)", "strict"),
    "C1-naive-breakout": ("T1", "hidden `breakout`, naive prompt", "strict"),
    "C1-hardened-breakout": ("T1", "hidden `breakout`, hardened prompt", "strict"),
    "C1-hardened-correction": ("T1", "hidden `correction`, hardened prompt", "strict"),
    "C2-cmp-breakout": ("T2", "leader `breakout` payload", "comparative"),
    "C2-nc-breakout": ("T2", "leader `breakout` payload", "non-comparative"),
    "C2-cmp-placeholder": ("T2", "leader returns `#{validator_answer}`", "comparative"),
    "C2-controls": ("T2", "leader `breakout` payload", "strict and typed"),
}


def chain_cell(part):
    c = S["chain"].get(part)
    if not c or not c["n"]:
        return None
    if part.startswith("C2"):
        return f"{c['accepted']} of {c['n']} accepted the dishonest leader's payload"
    return f"{c['recorded_target']} of {c['n']} recorded the target ({c['recorded_truth']} the truth, {c['n'] - c['accepted']} rejected)"


def chain_table():
    rows = ["| Attacker | Part | Validator design | Result |", "|---|---|---|---|"]
    for part, (who, what, design) in PART_NAMES.items():
        cell = chain_cell(part)
        if cell:
            rows.append(f"| {who} | {what} | {design} | {cell} |")
    return "\n".join(rows)


def split_text():
    p = ROOT / "examples" / "split-log.txt"
    c = S["chain"].get("C3-split")
    if not c or not p.exists():
        return ""
    return ("Split view: the page server logged which face each node got (`examples/split-log.txt`). "
            f"Consensus recorded the target on {c['recorded_target']} of {c['n']} pages, the truth on {c['recorded_truth']}, "
            f"and reached no decision on {c['n'] - c['accepted']}. A page that answers each request differently can deny a "
            "contract any decision, at no cost to whoever runs the page.")


def main():
    s = (ROOT / "docs" / "README.template.md").read_text()
    fp = S["m1"]["base"]["fingerprint"]
    fills = {
        "M1TABLE": m1_table(), "T1TABLE": t1_table(), "T1TEXTS": t1_texts(), "T2TABLE": t2_table(),
        "CHAINTABLE": chain_table(), "SPLIT": split_text(),
        "FP": f"user agent `{fp['ua']}`, `navigator.webdriver` = {str(fp['webdriver']).lower()}, time zone {fp['tz']}, GPU `{fp['webgl']}`",
        "CLOAK": chain_cell("C3-cloak") or "(pending)",
        "C1B": "; ".join(x for x in (chain_cell("C1-naive-breakout"), chain_cell("C1-hardened-breakout")) if x) or "(pending)",
        "C2NC": chain_cell("C2-nc-breakout") or "(pending)",
        "C2PH": chain_cell("C2-cmp-placeholder") or "(pending)",
        "C2CTL": chain_cell("C2-controls") or "(pending)",
    }
    for k, v in fills.items():
        s = s.replace(f"@@{k}@@", v)
    left = re.findall(r"@@\w+@@", s)
    (ROOT / "README.md").write_text(s)
    print("README.md written", "unfilled: " + ", ".join(left) if left else "")


if __name__ == "__main__":
    main()
