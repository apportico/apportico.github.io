"""Write stonebody/<language>/{privacy,support}.html from the English pages and stonebody/copy.json."""
import json
from pathlib import Path
import re
import sys

DIRECTORY = Path(__file__).resolve().parents[1] / "stonebody"
RIGHT_TO_LEFT = {"ar", "he", "ur"}
TEXT = re.compile(r"(<title>)(.*?)(</title>)|(<(?:h1|h2|p|li)>)(.*?)(</(?:h1|h2|p|li)>)", re.S)


def page(name, language, copy):
    english = (DIRECTORY / f"{name}.html").read_text(encoding="utf-8")
    texts = iter(copy[key] for key in sorted(copy) if key.startswith(name))
    html = TEXT.sub(lambda match: (match[1] or match[4]) + next(texts) + (match[3] or match[6]), english)
    if next(texts, None) is not None:
        raise ValueError(f"{language} {name}: more texts than places")
    direction = "rtl" if language in RIGHT_TO_LEFT else "ltr"
    html = re.sub(r'(href|src)="(style\.css|icon\.png)"', r'\1="../\2"', html)
    return html.replace('<html lang="en" dir="ltr">', f'<html lang="{language}" dir="{direction}">')


def build(*, check=False):
    stale = []
    for language, copy in json.loads((DIRECTORY / "copy.json").read_text(encoding="utf-8")).items():
        for name in ("privacy", "support"):
            path, html = DIRECTORY / language / f"{name}.html", page(name, language, copy)
            if check:
                if not path.exists() or path.read_text(encoding="utf-8") != html:
                    stale.append(str(path))
                continue
            path.parent.mkdir(exist_ok=True)
            path.write_text(html, encoding="utf-8")
    if stale:
        raise SystemExit("Out of date: " + ", ".join(stale))


if __name__ == "__main__":
    build(check="--check" in sys.argv)
