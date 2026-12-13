"""Arabic normalization for output matching (same rules as nass-mcp / arabic-eval-gate)."""
from __future__ import annotations

import re

_DIAC = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize(text: str) -> str:
    t = _DIAC.sub("", str(text)).translate(_DIGITS)
    t = re.sub("[إأآٱ]", "ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    t = re.sub(r"(?<=\d)[,٬](?=\d{3})", "", t)  # 1,200 -> 1200
    t = re.sub(r"[^\w\s.]", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def contains(haystack: str, needle: str) -> bool:
    h, n = normalize(haystack), normalize(needle)
    if re.fullmatch(r"\d+(\.\d+)?", n):  # numbers must match as whole tokens
        return re.search(rf"(?<![\d.]){re.escape(n)}(?![\d]|\.\d)", h) is not None
    return n in h
