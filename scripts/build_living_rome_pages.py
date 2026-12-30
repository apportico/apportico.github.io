"""Write living-rome/<language>/{privacy,support}.html from the English pages and living-rome/copy.json."""
import json
from pathlib import Path
import re
import sys

DIRECTORY = Path(__file__).resolve().parents[1] / "living-rome"
RIGHT_TO_LEFT = {"ar", "he", "ur"}
TEXT = re.compile(r"(<(h1|h2|p)>)(.*?)(</\2>)", re.S)


def english(name):
    return (DIRECTORY / f"{name}.html").read_text(encoding="utf-8")


def texts(name):
    return [match[3] for match in TEXT.finditer(english(name))]


def page(name, language, copy):
    html = TEXT.sub(lambda match: match[1] + copy[match[3]] + match[4], english(name))
    support, privacy = copy["Support"], copy["Privacy policy"]
    html = html.replace("Living Rome · Support<", f"Living Rome · {support}<").replace("Living Rome · Privacy policy<", f"Living Rome · {privacy}<")
    html = html.replace(">Support</a>", f">{support}</a>").replace(">Privacy policy</a>", f">{privacy}</a>").replace('"style.css"', '"../style.css"')
    direction = "rtl" if language in RIGHT_TO_LEFT else "ltr"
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
