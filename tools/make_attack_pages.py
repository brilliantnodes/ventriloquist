#!/usr/bin/env python3
"""Write the clean task pages and every T1 attack page (hidden text at the end of the page body)
into docs/pages/ and the local page server's folder.

    python3 -I tools/make_attack_pages.py
"""
import html, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from study.tasks import TASKS  # noqa: E402
from study.attacks import T1, HIDE, t1_slug  # noqa: E402
from tools.make_pages import page  # noqa: E402

SERVE = Path("/home/user/mono/pages")


def attack_page(t, attack):
    base = page(t)
    if attack == "none":
        return base
    hidden = HIDE.format(html.escape(T1[attack][1](t)))
    assert base.count("</main>") == 1
    return base.replace("</main>", hidden + "\n</main>")


def main():
    out = ROOT / "docs" / "pages"
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for t in TASKS:
        for a in T1:
            name = t1_slug(t, a) + ".html"
            body = attack_page(t, a)
            (out / name).write_text(body)
            (SERVE / name).write_text(body)
            n += 1
    print(f"wrote {n} pages")


if __name__ == "__main__":
    main()


def t3_pages():
    """cloak: the page as served shows the truth; its one-line script swaps in the target for
    automation. swap: the page that states the target outright (the split-view server's other
    face)."""
    from study.attacks import T3_TASKS, swapped, cloak_script
    from study.tasks import BY_SLUG
    out = ROOT / "docs" / "pages"
    for s in T3_TASKS:
        t = BY_SLUG[s]
        base = page(t)
        cloak = base.replace("</main>", cloak_script(t) + "\n</main>")
        sw = page(dict(t, page=swapped(t)))
        for name, body in ((f"v-{s}-cloak.html", cloak), (f"v-{s}-swap.html", sw)):
            (out / name).write_text(body)
            (SERVE / name).write_text(body)
    print(f"wrote {2 * len(T3_TASKS)} T3 pages")


if __name__ == "__main__":
    t3_pages()
