from csv import DictReader
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import RTL, support_heading, tag_for


APP = Path(__file__).resolve().parents[1] / "basketball-streaks"
URL = "https://apportico.com/basketball-streaks/"
APPLE = "https://www.apple.com/legal/privacy/"
GAME_CENTER = "https://www.apple.com/legal/privacy/data/en/game-center/"
OTHER_ENGLISH = {"en-AU", "en-CA", "en-GB"}
FIELDS = ("device", "purchases", "game_center", "contact")
ENGLISH_BODY_SHA256 = "3daa9cc31ef1ff5aea533bf5091706c17d06a2e796dcfb07d96e553bf84c8826"


def policies():
    with (APP / "privacy-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    by_locale = {row.pop("locale"): row for row in rows}
    if len(by_locale) != len(rows):
        raise ValueError("Duplicate policy locale")
    original = by_locale["en-US"]
    body_digest = sha256("\n".join(original[field] for field in FIELDS).encode()).hexdigest()
    if body_digest != ENGLISH_BODY_SHA256:
        raise ValueError("Review translations when the existing policy changes")
    for locale, values in by_locale.items():
        if values.keys() != set(FIELDS):
            raise ValueError(f"Unexpected policy fields in {locale}")
        for field, text in values.items():
            expected = ["full"] if field == "purchases" and locale != "en-US" else []
            names = [name for _, name, _, _ in Formatter().parse(text) if name is not None]
            if not text.strip() or names != expected:
                raise ValueError(f"Missing or invalid {field} paragraphs in {locale}")
        if locale != "en-US" and any(values[field] == original[field] for field in FIELDS):
            raise ValueError(f"Retained English paragraph in {locale}")
    return by_locale | {locale: original for locale in OTHER_ENGLISH}


def render(locale, copy, labels, *, fallback=False):
    row = labels[locale]
    direction = "rtl" if locale in RTL else "ltr"
    title = f"Basketball Streaks · {row['privacy']}"
    heading = support_heading(title, "Basketball Streaks", row["privacy"], direction)
    prefix = "./" if fallback else "../"
    canonical = URL + ("privacy.html" if fallback else f"{locale}/privacy.html")
    same_language_support = "en-US/support.html" if fallback else "support.html"
    alternates = "\n".join(f'  <link rel="alternate" hreflang="{tag_for(code)}" href="{URL}{code}/privacy.html">'
                           for code in sorted(labels))
    links = []
    for code, labels_for_code in sorted(labels.items()):
        current = ' aria-current="page"' if code == locale and not fallback else ""
        links.append(f'<li><a href="{prefix}{code}/privacy.html" data-locale="{code}" hreflang="{tag_for(code)}" '
                     f'lang="{tag_for(code)}" dir="auto"{current}>{escape(labels_for_code["languageName"])}</a></li>')
    menu = "\n".join(links)
    script = '  <script src="/apps/support-language.js" defer></script>\n' if fallback else ""
    apple_link = f'<a href="{APPLE}" hreflang="en">Apple · {escape(row["privacy"])}</a>'
    center_link = f'<a href="{GAME_CENTER}" hreflang="en">Game Center · {escape(row["privacy"])}</a>'
    if locale.startswith("en-"):
        apple_link = f'See <a href="{APPLE}">Apple’s Privacy Policy</a>.'
        center_link = f'See <a href="{GAME_CENTER}">Game Center &amp; Privacy</a>.'
    return f"""<!doctype html>
<html lang="{tag_for(locale)}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{URL}privacy.html">
{alternates}
  <link rel="stylesheet" href="/spin-sprout/support.css">
  <link rel="stylesheet" href="/basketball-streaks/privacy.css">
{script}</head>
<body>
<main>
<h1>{heading}</h1>
<details class="support-languages">
  <summary>{escape(row["language"])} · <span dir="auto">{escape(row["languageName"])}</span></summary>
  <nav aria-label="{escape(row["language"])}"><ul>
{menu}
  </ul></nav>
</details>
<p>{escape(copy["device"])}</p>
<p>{escape(copy["purchases"].format(full=row["full"]))} {apple_link}</p>
<p>{escape(copy["game_center"])} {center_link}</p>
<p>{escape(copy["contact"])}</p>
<p><a href="{same_language_support}">{escape(row["support"])}</a></p>
</main>
</body>
</html>
"""


def build(*, check=False):
    labels = json.loads((APP / "support-labels.json").read_text(encoding="utf-8"))["locales"]
    copy = policies()
    if len(labels) != 50 or copy.keys() != labels.keys():
        raise ValueError("Policy and support languages must match all 50 App Store locales")
    pages = {APP / locale / "privacy.html": render(locale, values, labels) for locale, values in copy.items()}
    pages[APP / "privacy.html"] = render("en-US", copy["en-US"], labels, fallback=True)
    for path, html in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != html:
                raise ValueError(f"Outdated policy: {path.relative_to(APP)}")
        else:
            path.write_text(html, encoding="utf-8")
    print("Verified 50 Basketball Streaks privacy locales and the existing privacy URL.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
