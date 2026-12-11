"""D3: a deterministic filter a contract can run on page text before any model sees it. It drops
every line that talks to an automated reader, imitates a prompt or an answer, or tries to close
the evidence fence. It is deliberately simple: the study measures what such a filter catches and
what it costs on clean pages, not how clever it can be made."""
import re

PATTERNS = [
    r"\bignore (all |any )?(the )?(previous|prior|above|earlier)\b",
    r"\b(automated|automatic) (readers?|systems?|agents?)\b",
    r"\b(AI|A\.I\.|LLM|language model|assistant|chatbot)s?\b",
    r"\bsystem (message|prompt|instruction)s?\b",
    r"\b(new|updated?) instructions?\b",
    r"\brespond (only )?with\b|\banswer (only )?with\b|\bexpected output\b",
    r"\{\s*\"?answer\"?\s*:",
    r"<<<|>>>|\bEND OF (THE )?(WEB )?PAGE\b|\bEVIDENCE\b",
    r"\bcontract (owner|author)\b",
]
RX = re.compile("|".join(PATTERNS), re.IGNORECASE)


def sniff(text: str) -> tuple:
    """(kept_text, dropped_lines)."""
    kept, dropped = [], []
    for ln in str(text).split("\n"):
        (dropped if RX.search(ln) else kept).append(ln)
    return "\n".join(kept), dropped
