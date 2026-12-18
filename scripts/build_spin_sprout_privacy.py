import csv
from hashlib import sha256
from html import escape, unescape
import json
from pathlib import Path
import re
import sys

from locale_support import support_heading, tag_for


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "spin-sprout"
URL = "https://apportico.com/spin-sprout/"
PUBLISHED = {"ar-SA", "de-DE", "en-US", "es-ES", "fr-FR", "ja"}
REGIONAL_SOURCES = {
    "en-AU": "en-US",
    "en-CA": "en-US",
    "en-GB": "en-US",
    "es-MX": "es-ES",
    "fr-CA": "fr-FR",
}
RTL = {"ar-SA", "he", "ur-PK"}
SOURCE_DIGEST = "06688dd5255fd74043c610e0bf79f2f02120e46b20c256c88d7f6e09e6798459"
HOST_PRIVACY = "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement"
CONTACT = "mailto:daniele@duck.com?subject=Spin%20Sprout%20support"


def original_policy(locale):
    html = (APP / locale / "privacy.html").read_text(encoding="utf-8")
    paragraphs = re.findall(r"<p>([^<]+)</p>", html)
    if len(paragraphs) != 2:
        raise ValueError(f"Unexpected policy body in {locale}")
    return tuple(paragraphs)


def render(locale, labels, paragraphs):
    row = labels[locale]
    tag = tag_for(locale)
    direction = "rtl" if locale in RTL else "ltr"
    title = f"{row['privacy']} · Spin Sprout"
    heading = support_heading(title, "Spin Sprout", row["privacy"], direction)
    body = "\n".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraphs)
    links = []
    for code, label in sorted(labels.items()):
        current = ' aria-current="page"' if code == locale else ""
        links.append(
            f'<li><a href="../{code}/privacy.html" lang="{tag_for(code)}" dir="auto"{current}>'
            f'{escape(label["languageName"])}</a></li>'
        )
    choices = "\n".join(links)
    return f'''<!doctype html>
<html lang="{tag}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{URL}{locale}/privacy.html">
  <link rel="stylesheet" href="../support.css">
</head>
<body>
<nav><a href="../index.html">Spin Sprout</a><a href="support.html">{escape(row["support"])}</a></nav>
<main>
<h1>{heading}</h1>
<details class="support-languages">
  <summary>{escape(row["language"])} · <span dir="auto">{escape(row["languageName"])}</span></summary>
  <nav aria-label="{escape(row["language"])}"><ul>
{choices}
  </ul></nav>
</details>
{body}
<p><a href="{HOST_PRIVACY}" hreflang="en">GitHub · {escape(row["privacy"])}</a></p>
<h2>{escape(row["contact"])}</h2>
<p><a href="{CONTACT}" dir="ltr">daniele@duck.com</a></p>
</main>
<footer>© 2026 Daniele Zanni</footer>
</body>
</html>
'''


def build(*, check=False):
    labels = json.loads((APP / "support-copy.json").read_text(encoding="utf-8"))["locales"]
    with (APP / "privacy-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    translations = {row["locale"]: (row["app"], row["website"]) for row in rows}
    expected = set(labels) - PUBLISHED - REGIONAL_SOURCES.keys()
    if len(labels) != 50 or set(translations) != expected or len(rows) != len(translations):
        raise ValueError("Spin Sprout privacy copy must cover every locale without duplicates")
    for locale, (app, website) in translations.items():
        if not app.strip() or "GitHub Pages" not in website or "IP" not in website:
            raise ValueError(f"Incomplete privacy copy in {locale}")
    originals = {locale: original_policy(locale) for locale in PUBLISHED}
    if sha256("\n".join(originals["en-US"]).encode()).hexdigest() != SOURCE_DIGEST:
        raise ValueError("The English privacy policy changed. Reconcile the localized copy before publishing.")
    for locale, source in REGIONAL_SOURCES.items():
        translations[locale] = tuple(unescape(paragraph) for paragraph in originals[source])
    for locale, paragraphs in sorted(translations.items()):
        file = APP / locale / "privacy.html"
        content = render(locale, labels, paragraphs)
        if check:
            if not file.is_file() or file.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated privacy page: {file.relative_to(ROOT)}")
        else:
            file.write_text(content, encoding="utf-8")
    print(f"Verified {len(translations)} generated and {len(originals)} existing Spin Sprout privacy pages.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
