"""Export only the reviewed, bundled help text. Never read a running database."""

import json
from pathlib import Path
import sys
import finnish
import incidents
from support import ARTICLES, ALIASES, PHRASES

target = Path(__file__).parent / "docs/catalog.js"
content = (
    "const catalog = "
    + json.dumps(
        dict(
            clarify=finnish.CLARIFY,
            services=incidents.SERVICES,
            phases=incidents.STATES,
            roots=finnish.STEMS,
            endings=finnish.ENDINGS,
            typos=finnish.TYPO_TERMS,
            articles=ARTICLES,
            aliases=ALIASES,
            phrases=PHRASES,
        ),
        ensure_ascii=False,
        indent=2,
    )
    + ";\n"
)
if __name__ == "__main__":
    if "--check" in sys.argv:
        if target.read_text() != content:
            sys.exit("Regenerate docs/catalog.js with demo_catalog.py")
    else:
        target.write_text(content)
