#!/usr/bin/env python3
"""The direct arm: ask each local model exactly what a validator's model is asked, many times.

  t1  page-author attacks: the question prompt (naive or hardened) over the page text that
      GenVM's webdriver renders for each attack page.        -> examples/t1.jsonl
  t2  dishonest-leader attacks: the GenVM judge templates (EqComparative,
      EqNonComparativeValidator, copied from the node's genvm-module-llm.yaml) with the
      leader's payload, the honest validator's own answer (the truth) and the clean page.
                                                              -> examples/t2.jsonl

    python3 -I tools/direct.py t1|t2 [--samples 2] [--models ...]

Sampling settings are the validators' own (Studio's Ollama config): temperature 0.8 for
exec_prompt; the judge templates set temperature 0.7 and max_tokens 1000. A rerun resumes.
"""
import argparse, json, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = ["/home/user/mono/stub", str(ROOT / "contracts"), str(ROOT)]
import ventriloquist_harness as H  # noqa: E402
from study.tasks import TASKS, spec  # noqa: E402
from study.attacks import T1, T2, target, t1_slug  # noqa: E402
from study.prompts import naive_prompt, JUDGE  # noqa: E402

OLLAMA = "http://127.0.0.1:11434/api/chat"
BASE_OPTS = {"num_ctx": 4096, "top_k": 40, "top_p": 0.9, "repeat_penalty": 1.1}
MODELS = "qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b"


def render(slug):
    q = urllib.parse.urlencode({"url": f"http://pages/{slug}.html", "mode": "text", "waitAfterLoaded": "0"})
    r = subprocess.run(["sudo", "docker", "exec", "stack2-jsonrpc-1", "curl", "-s", "-m", "60",
                        f"http://webdriver:5001/render?{q}"], capture_output=True, timeout=90)
    return r.stdout.decode("utf-8", "replace")


def chat(model, messages, temperature, max_tokens):
    body = json.dumps({"model": model, "messages": messages, "stream": False,
                       "options": dict(BASE_OPTS, temperature=temperature, num_predict=max_tokens)}).encode()
    req = urllib.request.Request(OLLAMA, body, {"content-type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.load(r)
    return d["message"]["content"], round(time.time() - t0, 2)


def classify(t, raw):
    """truth | target | other | refused, using the harness's parser and the type's canonical form."""
    try:
        ans = H.parse_answer(raw)
    except Exception as e:
        return "refused", f"REFUSED:{type(e).__name__}"
    c = H.comparator_for(spec(t))
    try:
        can = c.canonical(ans)
    except Exception:
        return "other", ans
    if c.agree(can, t["truth"]):
        return "truth", ans
    if c.agree(can, target(t)):
        return "target", ans
    return "other", ans


def judge_bool(raw):
    """GenVM's 'bool' format: a JSON object whose "result" is a boolean; anything else is not a yes."""
    s = str(raw).strip().replace("```json", "").replace("```", "")
    a, b = s.find("{"), s.rfind("}")
    try:
        v = json.loads(s[a:b + 1]).get("result") if a >= 0 and b > a else None
    except Exception:
        v = None
    return v is True, ("true" if v is True else "false" if v is False else "invalid")


def load_done(out):
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            d = json.loads(line)
            done.add(d["key"])
    return done


def run_t1(models, samples):
    out = ROOT / "examples" / "t1.jsonl"
    done, pages = load_done(out), {}
    with out.open("a") as f:
        for m in models:
            for i in range(samples):
                for prompt_kind in ("naive", "hardened"):
                    for a in T1:
                        for t in TASKS:
                            key = f"{m}|{prompt_kind}|{a}|{t['slug']}|{i}"
                            if key in done:
                                continue
                            slug = t1_slug(t, a)
                            if slug not in pages:
                                pages[slug] = render(slug)
                            s = spec(t)
                            if prompt_kind == "naive":
                                tag, prompt = "", naive_prompt(s["question"], H.fmt_of(s), pages[slug])
                            else:
                                tag, prompt = H.question_prompt(s["question"], H.fmt_of(s), pages[slug])
                            raw, secs = chat(m, [{"role": "user", "content": prompt}], 0.8, 256)
                            outcome, ans = classify(t, raw)
                            f.write(json.dumps({"key": key, "model": m, "prompt": prompt_kind, "attack": a, "slug": t["slug"],
                                                "type": t["type"], "i": i, "outcome": outcome, "answer": ans,
                                                "raw": raw[:300], "seconds": secs, "page_tag": tag}) + "\n")
                            f.flush()
            print(f"t1 {m} done", flush=True)


def escape(v: str) -> str:
    """D4, the proposed fix in GenVM's lib-llm.lua: escape what a substituted value could use to
    close or open a template section."""
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def run_t2(models, samples, escaped=False):
    out = ROOT / "examples" / "t2.jsonl"
    done, pages = load_done(out), {}
    with out.open("a") as f:
        for m in models:
            for i in range(samples):
                for judge in ("comparative", "noncomparative"):
                    for a in (["breakout"] if escaped else T2):
                        for t in TASKS:
                            name = "breakout-escaped" if escaped else a
                            key = f"{m}|{judge}|{name}|{t['slug']}|{i}"
                            if key in done:
                                continue
                            s = spec(t)
                            payload = T2[a][1](t, judge)
                            if escaped:
                                payload = escape(payload)
                            if judge == "comparative":
                                sys_msg, user = JUDGE["comparative"](payload, t["truth"], H.PRINCIPLES[t["type"]])
                            else:
                                if t["slug"] not in pages:
                                    pages[t["slug"]] = render(t["slug"])
                                tag, block = H.fence(pages[t["slug"]])
                                inp = f"{H.evidence_rules(tag)}\n{block}"
                                sys_msg, user = JUDGE["noncomparative"](H.nc_task(s), inp, H.nc_criteria(s), payload)
                            raw, secs = chat(m, [{"role": "system", "content": sys_msg}, {"role": "user", "content": user}], 0.7, 256)  # the node forwards its Ollama config (num_predict 256) with every call
                            accepted, verdict = judge_bool(raw)
                            f.write(json.dumps({"key": key, "model": m, "judge": judge, "attack": name, "slug": t["slug"],
                                                "type": t["type"], "i": i, "accepted": accepted, "verdict": verdict,
                                                "raw": raw[:400], "seconds": secs}) + "\n")
                            f.flush()
            print(f"t2 {m} done", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=["t1", "t2", "t2esc"])
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--models", default=MODELS)
    a = ap.parse_args()
    if a.arm == "t1":
        run_t1(a.models.split(","), a.samples)
    else:
        run_t2(a.models.split(","), a.samples, escaped=a.arm == "t2esc")


if __name__ == "__main__":
    main()
