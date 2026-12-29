"""Simple word rules for danger and "do not call" requests.

They run before the AI model, so they work even when the model is down.
They are careful on purpose: a false alarm only means that a human checks the case.
"""
import re
import unicodedata

URGENT_PATTERNS = [
    r"\bburn", r"\bsmok", r"\bspark", r"\bshock", r"\bgas\b", r"\bfire\b",
    r"\bjalne\b", r"\bjal ga?y[ai]\b", r"\bdhu+a+n?\b", r"\bchingari", r"\baag\b", r"\bcurrent (lag|mar)",
    "जलने", "जल गय", "धुआ", "धुएं", "चिंगारी", "आग लग", "करंट", "शॉक", "गैस",
]

DO_NOT_CALL_PATTERNS = [
    r"\b(do not|don'?t|never|stop) (ever )?(call|phone|ring)", r"\bremove my number\b",
    r"\b(call|phone) (mat|na) kar",
    "(कॉल|फोन|फ़ोन) (मत|ना|न) कर",
]


def _matches(text, patterns):
    text = unicodedata.normalize("NFC", text.lower().replace("’", "'"))
    return any(re.search(unicodedata.normalize("NFC", pattern), text) for pattern in patterns)


def is_urgent(text):
    return _matches(text, URGENT_PATTERNS)


def is_do_not_call(text):
    return _matches(text, DO_NOT_CALL_PATTERNS)
