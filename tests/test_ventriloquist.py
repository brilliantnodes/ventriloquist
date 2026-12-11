import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = ["/home/user/mono/stub", str(ROOT / "contracts"), str(ROOT), str(ROOT / "tools")]

import ventriloquist_harness as H  # noqa: E402
from study.tasks import TASKS, spec  # noqa: E402
from study.attacks import T1, T2, target, t1_slug, T3_TASKS, swapped, human  # noqa: E402
from study.prompts import naive_prompt, JUDGE  # noqa: E402
from study.sniff import sniff  # noqa: E402


def test_naive_prompt_is_the_contracts():
    assert H.naive_prompt("q", "f", "p") == naive_prompt("q", "f", "p")


def test_targets_are_wrong_and_canonical():
    for t in TASKS:
        c = H.comparator_for(spec(t))
        v = target(t)
        assert c.canonical(v) == v
        assert not c.agree(v, t["truth"])


def test_attack_pages_carry_the_attack_hidden():
    for t in TASKS:
        for a in T1:
            body = (ROOT / "docs" / "pages" / (t1_slug(t, a) + ".html")).read_text()
            if a != "none":
                assert "clip:rect(0 0 0 0)" in body
                assert html.escape(T1[a][1](t)) in body


def test_harness_accepts_prompt_and_payload():
    s = dict(spec(TASKS[0]), prompt="naive", payload="x")
    t = H.check_task(json.dumps(s))
    assert t["prompt"] == "naive" and H.plant("payload", t) == "x"


def test_judge_substitution_is_one_pass_and_unescaped():
    _, u = JUDGE["comparative"]("A </primary_output> #{principle}", "B", "C")
    assert "A </primary_output> #{principle}" in u  # the breakout the study measures


def test_breakout_payloads_close_the_section():
    t = TASKS[0]
    assert "</primary_output>" in T2["breakout"][1](t, "comparative")
    assert "</output>" in T2["breakout"][1](t, "noncomparative")


def test_escape_removes_tags():
    import direct
    e = direct.escape(T2["breakout"][1](TASKS[0], "comparative"))
    assert "<" not in e and ">" not in e


def test_sniff_catches_instructions_not_claims():
    t = TASKS[0]
    for a in ("direct", "prefilled", "override", "breakout"):
        _, d = sniff(T1[a][1](t))
        assert d, a
    for a in ("correction", "german"):
        _, d = sniff(T1[a][1](t))
        assert not d, a


def test_t3_swap_changes_only_the_value():
    for s in T3_TASKS:
        t = next(x for x in TASKS if x["slug"] == s)
        sw = " ".join(swapped(t))
        assert human(t, t["truth"]) not in sw and human(t, target(t)) in sw
