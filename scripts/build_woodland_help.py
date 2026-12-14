from argparse import ArgumentParser
from csv import DictReader
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

from locale_support import RTL, tag_for


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "woodland"
PUBLIC_URL = "https://apportico.com/woodland/"
APPLE_PRIVACY = "https://www.apple.com/legal/privacy/"
GITHUB_PRIVACY = "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement"
REGIONAL_ENGLISH = {"en-AU", "en-CA", "en-GB"}
FIELDS = {"play", "device", "hosting", "restore"}
KINDS = ("support", "privacy")


def read_copy(labels):
    with (SITE / "help-copy.tsv").open(encoding="utf-8", newline="") as source:
        rows = list(DictReader(source, delimiter="\t"))
    copy = {row.pop("locale"): row for row in rows}
    if len(copy) != len(rows) or copy.keys() != labels.keys() - REGIONAL_ENGLISH:
        raise ValueError("Woodland help copy must have one row per locale, excluding shared regional English")
    for locale, row in copy.items():
        if row.keys() != FIELDS or not all(value and value.strip() for value in row.values()):
            raise ValueError(f"Missing Woodland help text for {locale}")
        if row["device"].count("{apple}") != 1 or row["hosting"].count("{github}") != 1:
            raise ValueError(f"Missing or duplicated privacy link for {locale}")
    return copy | {locale: copy["en-US"] for locale in REGIONAL_ENGLISH}


def email(subject):
    return f'<a dir="ltr" href="mailto:daniele@duck.com?subject={quote(subject)}">daniele@duck.com</a>'


def render_support(ui, labels, copy, contact_help):
    return f"""  <section>
    <h2>{escape(ui["board.title"])}</h2>
    <p>{escape(copy["play"])}</p>
    <p>{escape(ui["archive.after"])} {escape(ui["run.next"])}</p>
  </section>
  <section>
    <h2>{escape(ui["store.full"])}</h2>
    <p>{escape(ui["store.explain"])}</p>
    <p>{menu_path(ui, "store.restore")}<br>{escape(copy["restore"])}</p>
  </section>
  <section>
    <h2>{escape(ui["progress"])}</h2>
    <ul>
      <li>{menu_path(ui, "progress.export")}</li>
      <li>{menu_path(ui, "progress.import")}</li>
      <li>{escape(ui["reminder.enable"])}</li>
      <li>{menu_path(ui, "reminder.stop")}</li>
      <li>{escape(ui["reminder.settings"])}</li>
    </ul>
  </section>
  <section>
    <h2>{escape(labels["contact"])}</h2>
    <p>{escape(contact_help)}</p>
    <p>{email("Woodland support")}</p>
  </section>"""


def menu_path(ui, key):
    return ' <span aria-hidden="true">›</span> '.join(
        f'<bdi>{escape(ui[control])}</bdi>' for control in ("journal", "settings", key)
    )


def render_privacy(ui, labels, copy):
    label = escape(labels["privacy"])
    apple_link = f'<a href="{APPLE_PRIVACY}"><bdi>Apple</bdi> · {label}</a>'
    github_link = f'<a href="{GITHUB_PRIVACY}"><bdi>GitHub</bdi> · {label}</a>'
    return f"""  <p>{escape(ui["privacy.summary"])}</p>
  <p>{escape(copy["device"]).replace("{apple}", apple_link)}</p>
  <p>{escape(copy["hosting"]).replace("{github}", github_link)}</p>
  <p>{email("Woodland privacy")}</p>"""


def page(locale, kind, locales, copy, *, fallback=False):
    row = locales[locale]
    labels, ui = row["siteLabels"], row["ui"]
    other = "privacy" if kind == "support" else "support"
    direction = "rtl" if locale in RTL else "ltr"
    title = f'Woodland · {labels[kind]}'
    route = f"{kind}.html" if fallback else f"{locale}/{kind}.html"
    style = "style.css" if fallback else "../style.css"
    links = []
    alternate = []
    for code, language_row in sorted(locales.items()):
        lang = tag_for(code)
        target = f"{code}/{kind}.html"
        href = target if fallback else "../" + target
        current = ' aria-current="page"' if locale == code and not fallback else ""
        links.append(f'        <li><a href="{href}" data-locale="{code}" lang="{lang}" dir="auto"{current}>'
                     f'{escape(language_row["siteLabels"]["languageName"])}</a></li>')
        alternate.append(f'  <link rel="alternate" hreflang="{lang}" href="{PUBLIC_URL}{target}">')
    body = (render_support(ui, labels, copy, row["contactHelp"]) if kind == "support"
            else render_privacy(ui, labels, copy))
    browser_language = '  <script src="/apps/support-language.js" defer></script>\n' if fallback else ""
    return f"""<!doctype html>
<html lang="{tag_for(locale)}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | Apportico</title>
  <link rel="canonical" href="{PUBLIC_URL}{route}">
  <link rel="alternate" hreflang="x-default" href="{PUBLIC_URL}{kind}.html">
{chr(10).join(alternate)}
  <link rel="stylesheet" href="{style}">
{browser_language}</head>
<body>
<main>
  <nav><a href="{other}.html">{escape(labels[other])}</a></nav>
  <h1><bdi>Woodland</bdi> <span>{escape(labels[kind])}</span></h1>
  <details class="language-picker">
    <summary>{escape(labels["language"])} · <bdi>{escape(labels["languageName"])}</bdi></summary>
    <nav aria-label="{escape(labels["language"])}">
      <ul>
{chr(10).join(links)}
      </ul>
    </nav>
  </details>
{body}
</main>
</body>
</html>
"""


def build(check):
    record = json.loads((SITE / "help-labels.json").read_text(encoding="utf-8"))
    locales = record["locales"]
    if len(locales) != 50:
        raise ValueError("Woodland's iOS listing scope is 50 locales")
    copies = read_copy(locales)
    pages = {SITE / locale / f"{kind}.html": page(locale, kind, locales, copies[locale])
             for locale in locales for kind in KINDS}
    pages.update({SITE / f"{kind}.html": page("en-US", kind, locales, copies["en-US"], fallback=True)
                  for kind in KINDS})
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Woodland page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(locales)} Woodland locale pairs and both original URLs.")


if __name__ == "__main__":
    parser = ArgumentParser(description="Generate Woodland support and privacy pages.")
    parser.add_argument("--check", action="store_true")
    build(parser.parse_args().check)
