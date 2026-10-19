"""Text normalisation (norm-v1) and hosted-exposure masking (exposure-v1).

Canonical records keep the raw strings untouched. These functions only build the derived views:
`normalize` for the cleaned text, `mask` for the view that may be embedded or sent to the hosted
generator. Rules are deliberately small so negation, numbers, units and names are never altered.
"""

import html
import re
import unicodedata

NORMALIZATION_VERSION = "norm-v1"
EXPOSURE_VERSION = "exposure-v1"

_BLOCK_TAG = re.compile(r"<\s*/?\s*(?:br|p|div)\b[^>]*>", re.IGNORECASE)
_INLINE_TAG = re.compile(r"<\s*/?\s*(?:span|a|b|i|u|em|strong)\b[^>]*>", re.IGNORECASE)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SPACES = re.compile(r"[ \t ]+")
_MANY_NEWLINES = re.compile(r"\n{3,}")

# Trailing sentence punctuation after a URL stays in the text.
_URL = re.compile(r"(?:https?://|www\.)\S+?(?=[.,;:!?)\]]*(?:\s|$))", re.IGNORECASE)
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
_MASKS = (("URL", _URL), ("EMAIL", _EMAIL), ("PHONE", _PHONE))


def normalize(s: str) -> tuple[str, list[str]]:
    """Return the norm-v1 view of `s` and the names of the steps that changed it."""
    steps = []

    def apply(name: str, new: str) -> None:
        nonlocal s
        if new != s:
            steps.append(name)
            s = new

    apply("html_unescape", html.unescape(s))
    apply("html_block_tags", _BLOCK_TAG.sub("\n", s))
    apply("html_inline_tags", _INLINE_TAG.sub("", s))
    apply("unicode_nfc", unicodedata.normalize("NFC", s))
    apply("newlines", s.replace("\r\n", "\n").replace("\r", "\n"))
    apply("control_chars", _CONTROL.sub("", s))
    lines = [_SPACES.sub(" ", line).strip() for line in s.split("\n")]
    apply("whitespace", _MANY_NEWLINES.sub("\n\n", "\n".join(lines)).strip())
    return s, steps


def mask(s: str) -> tuple[str, list[dict]]:
    """Replace URLs, e-mail addresses and phone numbers with placeholders.

    Returns the masked string and one entry per replacement (type and span in the input string).
    """
    found = []
    for kind, pattern in _MASKS:
        for m in pattern.finditer(s):
            if not any(m.start() < f["end"] and f["start"] < m.end() for f in found):
                found.append({"type": kind, "start": m.start(), "end": m.end()})
    found.sort(key=lambda f: f["start"])
    out, pos = [], 0
    for f in found:
        out.append(s[pos : f["start"]])
        out.append(f"[{f['type']}]")
        pos = f["end"]
    out.append(s[pos:])
    return "".join(out), found
