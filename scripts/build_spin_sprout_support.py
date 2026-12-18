from html import escape
import json
from pathlib import Path
import sys

from build_spin_sprout_privacy import build as build_privacy
from locale_support import support_heading


ROOT = Path(__file__).resolve().parents[1]
SUPPORT = ROOT / "spin-sprout"
URL = "https://apportico.com/spin-sprout/"
RTL = {"ar-SA", "he", "ur-PK"}
SECTIONS = (
    ("create", ("input", "choices")),
    ("howToPick", ("oneOff", "group", "weight")),
    ("groupRound", ("undo", "reset", "edit")),
    ("settings", ("backups", "recover")),
)


def language_tag(locale):
    return "nb" if locale == "no" else locale


def path_for(locale):
    return f"{locale}/support.html"


def language_path(locale):
    return path_for(locale) + ("?lang=en-US" if locale == "en-US" else "")


def page(locale, copy, policies, *, fallback=False):
    row = copy[locale]
    base_path = "./" if fallback else "../"
    lang = language_tag(locale)
    direction = "rtl" if locale in RTL else "ltr"
    title = f'{row["support"]} · Spin Sprout'
    title_markup = support_heading(title, "Spin Sprout", row["support"], direction)
    policy_locale = locale if locale in policies else "en-US"
    english_notice = ' <span lang="en" dir="ltr">(English)</span>' if not locale.startswith("en-") and policy_locale == "en-US" else ""
    links = []
    for code, text in sorted(copy.items()):
        selection = ' aria-current="page"' if code == locale and not fallback else ""
        links.append(f'<li><a href="{base_path}{language_path(code)}" data-locale="{code}" lang="{language_tag(code)}" '
                     f'dir="auto"{selection}>{escape(text["languageName"])}</a></li>')
    choices = "\n".join(links)
    alternatives = "\n".join(f'<link rel="alternate" hreflang="{language_tag(code)}" href="{URL}{path_for(code)}">' for code in sorted(copy))
    browser_language = '  <script src="/apps/support-language.js" defer></script>\n' if fallback or locale == "en-US" else ""
    old_paragraph = row.get("existingGuide")
    if old_paragraph:
        content = f'<p>{escape(old_paragraph)}</p>'
    else:
        sections = []
        for title_key, paragraphs in SECTIONS:
            device = ' <span class="support-platform" dir="ltr">iPhone · iPad</span>' if title_key == "settings" else ""
            body = "\n".join(f'<p>{escape(row[key])}</p>' for key in paragraphs)
            sections.append(f'<section><h2>{escape(row[title_key])}{device}</h2>\n{body}</section>')
        content = "\n".join(sections)
    return f'''<!doctype html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{URL}{'support.html' if fallback else path_for(locale)}">
  <link rel="alternate" hreflang="x-default" href="{URL}support.html">
{alternatives}
  <link rel="stylesheet" href="{base_path}support.css">
{browser_language}</head>
<body>
<nav><a href="{base_path}index.html">Spin Sprout</a><a href="{base_path}{policy_locale}/privacy.html">{escape(row['privacy'])}{english_notice}</a></nav>
<main>
<h1>{title_markup}</h1>
<details class="support-languages">
  <summary>{escape(row['language'])} · <span dir="auto">{escape(row['languageName'])}</span></summary>
  <nav aria-label="{escape(row['language'])}"><ul>{choices}</ul></nav>
</details>
{content}
<h2>{escape(row['contact'])}</h2>
<p><a href="mailto:daniele@duck.com?subject=Spin%20Sprout%20support" dir="ltr">daniele@duck.com</a></p>
</main>
<footer>© 2026 Daniele Zanni</footer>
</body>
</html>
'''


def build(*, check=False):
    build_privacy(check=check)
    copy = json.loads((SUPPORT / "support-copy.json").read_text(encoding="utf-8"))["locales"]
    required = {"support", "privacy", "language", "languageName", "contact", *(title for title, _ in SECTIONS),
                *(key for _, keys in SECTIONS for key in keys)}
    if len(copy) != 50 or any(not required <= row.keys() or not all(row[k] for k in required) for row in copy.values()):
        raise ValueError("Incomplete Spin Sprout support copy or original app labels")
    policies = {file.parent.name for file in SUPPORT.glob("*/privacy.html")}
    if "en-US" not in policies:
        raise ValueError("Missing English privacy policy fallback")
    pages = {SUPPORT / path_for(locale): page(locale, copy, policies) for locale in copy}
    pages[SUPPORT / "support.html"] = page("en-US", copy, policies, fallback=True)
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(copy)} Spin Sprout locale routes and the fallback route.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
