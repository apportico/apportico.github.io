from csv import DictReader
from hashlib import sha256
from html import escape
from pathlib import Path
import re

from locale_support import RTL, support_heading, tag_for


DIRECTORY = Path(__file__).resolve().parents[1] / "night-garden"
URL = "https://apportico.com/night-garden/"
REGIONAL_ENGLISH = {"en-US", "en-AU", "en-CA", "en-GB"}
REGIONAL_COPY = {"es-MX": "es-ES", "fr-CA": "fr-FR"}
FIELD_NAMES = {"locale", "local", "cloud", "game", "tools", "contact"}
APPLE_PRIVACY = "https://www.apple.com/legal/privacy/"
GAME_CENTER_PRIVACY = "https://www.apple.com/legal/privacy/data/en/game-center/"
CONTACT = "mailto:daniele@duck.com?subject=Night%20Garden%20privacy"
PICKER = "night garden privacy language picker"


def picker(labels, selected=None):
    links = []
    for code, label in sorted(labels.items()):
        current = ' aria-current="page"' if code == selected else ""
        links.append(
            f'<li><a href="{URL}{code}/privacy.html" lang="{tag_for(code)}" dir="auto"{current}>'
            f'{escape(label["languageName"])}</a></li>'
        )
    label = labels[selected or "en-US"]
    choices = "\n".join(links)
    return (f'<details class="support-languages"><summary>{escape(label["language"])} · '
            f'<span dir="auto">{escape(label["languageName"])}</span></summary>\n<ul>{choices}</ul></details>')


def root_policy(labels):
    root = DIRECTORY / "privacy.html"
    source = root.read_text(encoding="utf-8")
    start = f"<!-- {PICKER} -->"
    end = f"<!-- /{PICKER} -->"
    if start in source:
        prefix, found = source.split(start)
        suffix = found.split(end)[1]
        original = prefix.removesuffix("\n") + suffix.removeprefix("\n")
    else:
        original = source
    body, = re.findall(r"<main>\n<h1>[^<]+</h1>\n(.*?)</main>", original, flags=re.S)
    body = body.removesuffix('<p><a href="support.html">Support</a></p>\n')
    if sha256(body.encode()).hexdigest() != EXPECTED_POLICY_BODY:
        raise ValueError("Night Garden's English policy changed. Reconcile the localized policies before publication.")
    marker = f"{start}\n{picker(labels)}\n{end}"
    root_html = original.replace("</h1>", f"</h1>\n{marker}\n", 1)
    return root, root_html, body


def localized_body(copy, labels):
    privacy = escape(labels["privacy"])
    return f"""<h2>{escape(labels["data"])}</h2>
<p>{escape(copy["local"])}</p>
<h2>iCloud</h2>
<p>{escape(copy["cloud"])} <a href="{APPLE_PRIVACY}">Apple · {privacy}</a></p>
<h2>Game Center</h2>
<p>{escape(copy["game"])} <a href="{GAME_CENTER_PRIVACY}" hreflang="en">Game Center · {privacy}</a></p>
<h2>{escape(labels["reminders"])} · {escape(labels["widget"])}</h2>
<p>{escape(copy["tools"])}</p>
<h2>{escape(labels["contact"])}</h2>
<p>{escape(copy["contact"])}</p>
<p><a href="{CONTACT}" dir="ltr">daniele@duck.com</a></p>
"""


def page(locale, labels, body, alternates):
    label = labels[locale]
    direction = "rtl" if locale in RTL else "ltr"
    title = f'Night Garden · {label["privacy"]}'
    heading = support_heading(title, "Night Garden", label["privacy"], direction)
    return f"""<!doctype html>
<html lang="{tag_for(locale)}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<link rel="canonical" href="{URL}{locale}/privacy.html">
{alternates}
<link rel="stylesheet" href="../../spin-sprout/support.css">
<style>html:lang(ur) body {{ line-height: 2.05 }} html:lang(ur) h1, html:lang(ur) h2 {{ line-height: 1.65 }}</style>
</head>
<body>
<nav><a href="../index.html">Night Garden</a><a href="support.html?lang={locale}">{escape(label["support"])}</a></nav>
<main>
<h1>{heading}</h1>
{picker(labels, locale)}
{body}</main>
</body>
</html>
"""


def pages(labels):
    with (DIRECTORY / "privacy-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    localized = {row["locale"]: row for row in rows}
    expected = set(labels) - REGIONAL_ENGLISH - REGIONAL_COPY.keys()
    if len(labels) != 50 or set(localized) != expected or len(rows) != len(localized):
        raise ValueError("The privacy policy requires copy for every Night Garden locale")
    for locale, copy in localized.items():
        if set(copy) != FIELD_NAMES or not all(value and value.strip() for value in copy.values()):
            raise ValueError(f"Missing policy copy for {locale}")
        if not ("CloudKit" in copy["cloud"] and "iCloud" in copy["cloud"] and "Game Center" in copy["game"]):
            raise ValueError(f"Missing platform disclosure for {locale}")
    root, root_html, english = root_policy(labels)
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{tag_for(locale)}" href="{URL}{locale}/privacy.html">' for locale in sorted(labels)
    )
    result = {root: root_html}
    for locale in sorted(labels):
        body = english if locale in REGIONAL_ENGLISH else localized_body(
            localized[REGIONAL_COPY.get(locale, locale)], labels[locale]
        )
        result[DIRECTORY / locale / "privacy.html"] = page(locale, labels, body, alternates)
    return result


EXPECTED_POLICY_BODY = "7084e2c5f622e8d06b9273391422d04cced41399e7aabe803668bc5c9f2ca8de"
