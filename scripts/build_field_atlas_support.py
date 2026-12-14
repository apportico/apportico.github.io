from csv import DictReader
from html import escape
import json
from pathlib import Path
from string import Formatter
import sys


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "field-atlas"
PUBLIC_URL = "https://apportico.com/field-atlas/"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
RTL = {"ar-SA", "he", "ur-PK"}
SECTIONS = {
    "journal": {"journal", "add"},
    "sync": {"settings", "export", "backup", "sync"},
    "purchase": {"settings", "map", "widgets", "restore"},
    "contact": set(),
}
HEADINGS = {"journal": "journal", "sync": "backup", "purchase": "restore"}


def path_for(locale):
    return f"{locale}/support.html"


def tag_for(locale):
    return "nb" if locale == "no" else locale


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in rows}
    if len(guides) != len(rows) or any(set(row) != SECTIONS.keys() for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Field Atlas support guides")
    for locale, row in guides.items():
        for section, expected in SECTIONS.items():
            fields = {field for _, field, _, _ in Formatter().parse(row[section]) if field is not None}
            if fields != expected or not row[section].strip():
                raise ValueError(f"Missing or unexpected in-app labels in {locale} {section}")
    return guides | {locale: guides["en-US"] for locale in REGIONAL_ENGLISH}


def page(locale, guide, labels, *, fallback=False):
    row = labels[locale]
    lang = tag_for(locale)
    direction = "rtl" if locale in RTL else "ltr"
    title = f'Field Atlas · {row["support"]}'
    base = "./" if fallback else "../"
    canonical = PUBLIC_URL + ("support.html" if fallback else path_for(locale))
    privacy_notice = "" if locale.startswith("en-") else ' <span lang="en" dir="ltr">(English)</span>'
    links, alternates = [], []
    for code, text in sorted(labels.items()):
        current = ' aria-current="page"' if code == locale and not fallback else ""
        links.append(f'<li><a href="{base}{path_for(code)}" data-locale="{code}" lang="{tag_for(code)}" '
                     f'dir="auto"{current}>{escape(text["languageName"])}</a></li>')
        alternates.append(f'<link rel="alternate" hreflang="{tag_for(code)}" href="{PUBLIC_URL}{path_for(code)}">')
    browser_language = '  <script src="/apps/support-language.js" defer></script>\n' if fallback else ""
    content = []
    for section, key in HEADINGS.items():
        instructions = escape(guide[section].format_map(row))
        content.append(f'<section><h2>{escape(row[key])}</h2><p>{instructions}</p></section>')
    return f"""<!doctype html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{PUBLIC_URL}support.html">
  {"\n  ".join(alternates)}
  <link rel="stylesheet" href="/spin-sprout/support.css">
{browser_language}</head>
<body>
<main>
<h1>{escape(title)}</h1>
<details class="support-languages">
  <summary>{escape(row["language"])} · <span dir="auto">{escape(row["languageName"])}</span></summary>
  <nav aria-label="{escape(row["language"])}"><ul>{"\n".join(links)}</ul></nav>
</details>
{"\n".join(content)}
<section>
  <h2>{escape(row["contact"])}</h2>
  <p>{escape(guide["contact"])}</p>
  <p><a href="mailto:daniele@duck.com?subject=Field%20Atlas%20support" dir="ltr">daniele@duck.com</a></p>
</section>
</main>
<footer><a href="{base}privacy.html">{escape(row["privacy"])}{privacy_notice}</a></footer>
</body>
</html>
"""


def build(*, check=False):
    guides = read_guides()
    label_source = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = label_source["locales"]
    if len(guides) != 50 or guides.keys() != labels.keys():
        raise ValueError("Field Atlas support guides and labels must cover the same 50 listing locales")
    required = SECTIONS["journal"] | SECTIONS["sync"] | SECTIONS["purchase"] | {
        "support", "privacy", "language", "languageName", "contact",
    }
    if any(set(row) != required or not all(row.values()) for row in labels.values()):
        raise ValueError("Missing translated Field Atlas labels")
    if not (DIRECTORY / "privacy.html").is_file():
        raise ValueError("Missing Field Atlas privacy policy")
    for shared_file in ("apps/support-language.js", "spin-sprout/support.css"):
        if not (ROOT / shared_file).is_file():
            raise ValueError(f"Missing shared support asset: {shared_file}")
    pages = {DIRECTORY / path_for(locale): page(locale, guide, labels) for locale, guide in guides.items()}
    pages[DIRECTORY / "support.html"] = page("en-US", guides["en-US"], labels, fallback=True)
    for path, body in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != body:
                raise ValueError(f"Outdated Field Atlas support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(body, encoding="utf-8")
    print(f"Verified {len(guides)} Field Atlas locale pages and the fallback route.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
