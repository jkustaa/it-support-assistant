"""Best-effort redaction, never a guarantee of anonymity."""

import re

MASK = "[peitetty]"
RULES = [
    r"(?i)\b(?:salasana(?:ni)?|password|token|api[_ -]?key|käyttäjätunnus|nimi|bearer)\b(?!\s+ei\s+toimi\s*[.!?]?$)(?:[ \t]*[:=]|[ \t]+)[^\n]+",
    r"(?i)https?://\S+|[\w.%+\-]+@[\w.\-]+",
    r"(?i)\b(?:ghp_|github_pat_|sk-)[\w-]+",
    r"(?i)\b\d{6}[+a-y-]\d{3}[a-z0-9]\b",
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    r"(?<!\w)(?:\+?\d[ ()-]?){7,15}\d(?!\w)",
    r"\b[A-ZÄÖÅ][a-zäöå]{2,} [A-ZÄÖÅ][a-zäöå]{2,}\b",
]
PATTERNS = [re.compile(pattern) for pattern in RULES]


def protect(text):
    if not isinstance(text, str) or len(text) > 2000:
        raise ValueError()
    for pattern in PATTERNS[:-1]:
        text = pattern.sub(MASK, text)
    products = {
        "Windows Update",
        "Company Portal",
        "Microsoft Entra",
        "Microsoft Intune",
        "Microsoft Teams",
        "Microsoft Office",
    }
    return PATTERNS[-1].sub(lambda m: m[0] if m[0] in products else MASK, text)
