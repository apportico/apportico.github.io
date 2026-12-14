from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SUPPORT = ROOT / "flag-detective"
URL = "https://apportico.com/flag-detective/"
REGIONAL_ENGLISH = {"en-AU": "English (Australia)", "en-CA": "English (Canada)", "en-GB": "English (U.K.)"}
RTL = {"ar-SA", "he", "ur-PK"}


def language_tag(locale):
    return "nb" if locale == "no" else locale


def read_copy():
    with (SUPPORT / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    copy = {row.pop("locale"): row for row in rows}
    if len(copy) != len(rows) or any(not all(row.values()) or set(row) != {
                                        "language", "play", "purchase", "gameCenter", "atlasHeading", "atlas"}
                                    for row in copy.values()):
        raise ValueError("Incomplete or duplicate Flag Detective support copy")
    for locale, language in REGIONAL_ENGLISH.items():
        copy[locale] = copy["en-US"] | {"language": language}
    return copy


def page(locale, copy, labels, *, fallback=False):
    row = copy[locale]
    label = labels[locale]
    lang = language_tag(locale)
    direction = "rtl" if locale in RTL else "ltr"
    relative_root = "./" if fallback else "../"
    canonical = URL if fallback else URL + f"{locale}/"
    title = f'Flag Detective · {label["support"]}'
    purchase = row["purchase"].format(restore=label["restore"])
    if row["purchase"].count("{restore}") != 1:
        raise ValueError(f"Missing or duplicate restore button label for {locale}")
    alternatives = "\n".join(f'<link rel="alternate" hreflang="{language_tag(code)}" href="{URL}{code}/">' for code in sorted(copy))
    choices = []
    for code, value in sorted(copy.items()):
        selection = ' aria-current="page"' if code == locale and not fallback else ""
        choices.append(f'<li><a href="{relative_root}{code}/" data-locale="{code}" lang="{language_tag(code)}" '
                       f'dir="auto"{selection}>{escape(value["language"])}</a></li>')
    choices = "\n".join(choices)
    browser_language = '  <script src="support-language.js" defer></script>\n' if fallback else ""
    privacy_language = ' <span lang="en" dir="ltr">(English)</span>' if not locale.startswith("en-") else ""
    return f'''<!doctype html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(row["play"])}">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{URL}">
{alternatives}
  <link rel="stylesheet" href="{relative_root}style.css">
{browser_language}</head>
<body>
<main>
  <header><a href="/">Apportico</a><a href="{relative_root}privacy.html">{escape(label['privacy'])}{privacy_language}</a></header>
  <h1>Flag Detective</h1>
  <details class="support-languages">
    <summary>{escape(label['language'])} · <span dir="auto">{escape(row['language'])}</span></summary>
    <nav aria-label="{escape(label['language'])}"><ul>{choices}</ul></nav>
  </details>
  <section>
    <h2>{escape(label['today'])}</h2>
    <p>{escape(row['play'])}</p>
  </section>
  <section id="atlas-regions">
    <h2>{escape(row['atlasHeading'])}</h2>
    <p>{escape(row['atlas'])}</p>
  </section>
  <section>
    <h2>{escape(label['unlock'])}</h2>
    <p>{escape(purchase)}</p>
  </section>
  <section>
    <h2>Game Center</h2>
    <p>{escape(row['gameCenter'])}</p>
  </section>
  <section>
    <h2>{escape(label['support'])}</h2>
    <p><a href="mailto:daniele@duck.com?subject=Flag%20Detective%20support" dir="ltr">daniele@duck.com</a></p>
  </section>
  <footer><span>© 2026 Daniele Zanni</span><a href="{relative_root}privacy.html">{escape(label['privacy'])}{privacy_language}</a></footer>
</main>
</body>
</html>
'''


def build(*, check=False):
    copy = read_copy()
    labels = json.loads((SUPPORT / "support-labels.json").read_text(encoding="utf-8"))["locales"]
    expected_labels = {"support", "restore", "privacy", "language", "today", "unlock"}
    if len(copy) != 50 or labels.keys() != copy.keys():
        raise ValueError("Support copy and app labels must cover the same 50 listing locales")
    if any(set(row) != expected_labels or not all(row.values()) for row in labels.values()):
        raise ValueError("Missing translated support labels")
    pages = {SUPPORT / locale / "index.html": page(locale, copy, labels) for locale in copy}
    pages[SUPPORT / "index.html"] = page("en-US", copy, labels, fallback=True)
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(copy)} Flag Detective locale routes and the fallback route.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
