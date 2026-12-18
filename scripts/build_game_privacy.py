from csv import DictReader
from html import escape
import json
from pathlib import Path
from string import Formatter
import sys
from urllib.parse import quote

from locale_support import RTL, support_heading, tag_for


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "apps"
HOST = "https://apportico.com/"
APPLE = "https://www.apple.com/legal/privacy/"
GAME_CENTER = "https://www.apple.com/legal/privacy/data/en/game-center/"
EXPECTED_FIELDS = {
    "device": {"app", "stage"},
    "icloud": {"stage"},
    "game_center": {"score"},
    "purchases": {"expansion"},
    "tight_purchases": {"full"},
}


def read_copy():
    with (ASSETS / "game-privacy-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    copy = {row.pop("locale"): row for row in rows}
    if len(copy) != len(rows):
        raise ValueError("Duplicate privacy locale")
    for locale, policy in copy.items():
        for field, text in policy.items():
            keys = {key for _, key, _, _ in Formatter().parse(text) if key is not None}
            if not text.strip() or keys != EXPECTED_FIELDS.get(field, set()):
                raise ValueError(f"Unexpected or empty privacy text for {locale}: {field}")
    return copy


def paragraphs(slug, app, locale, text, label):
    if locale.startswith("en-"):
        return "\n".join(app["englishPolicy"])

    def link(url, name, *, english=False):
        language = ' hreflang="en"' if english else ""
        return f' <a href="{escape(url)}"{language}>{escape(name)}</a>'

    apple_link = link(APPLE, f'Apple · {label["privacy"]}', english=True)
    if slug == "tight-spot":
        center_link = link(GAME_CENTER, f'Game Center · {label["privacy"]}', english=True)
        body = [
            escape(text["tight_data"]),
            escape(text["tight_purchases"].format(full=label["full"])) + apple_link,
            escape(text["tight_game_center"]) + center_link,
            escape(text["tight_contact"]),
        ]
    else:
        candle = slug == "candle-gremlins"
        stage = text["room" if candle else "level"]
        expansion = "Night Shift" if candle else label["hotel"]
        device = text["device"].format(app=app["app"], stage=stage)
        if candle:
            device = " ".join((text["account"], device, text["tutorial"], text["ads_candle"]))
        else:
            device = " ".join((device, text["ads_cheese"]))
        center = text["game_center"].format(score=text["manor" if candle else "campaign"])
        purchases = text["purchases"].format(expansion=expansion)
        services = " ".join((center, text["night_shift"], purchases)) if candle else f"{center} {purchases}"
        contact = link("mailto:daniele@duck.com?subject=" + quote(app["contactSubject"] + " privacy"), label["contact"])
        body = [
            escape(device),
            escape(text["icloud"].format(stage=stage)),
            escape(services) + apple_link,
            escape(text["support"]) + contact,
        ]
    return "\n".join(f"<p>{value}</p>" for value in body)


def page(slug, app, locale, labels, copy, *, entry=False, body=None, support_path="support.html",
         support_locale=None, default_policy_path="privacy.html", entry_path=None, app_path=None, language_family=None):
    label = labels[locale]
    direction = "rtl" if locale in RTL else "ltr"
    title = f'{app["app"]} · {label["privacy"]}'
    heading = support_heading(title, app["app"], label["privacy"], direction)
    base = HOST + slug + "/"
    entry_url = base + default_policy_path
    canonical = base + (entry_path or default_policy_path) if entry else f"{base}{locale}/privacy.html"
    support_url = f"{base}{support_locale or locale}/{support_path}"
    alternatives = "\n".join(
        f'  <link rel="alternate" hreflang="{tag_for(code)}" href="{base}{code}/privacy.html">'
        for code in sorted(labels)
    )
    choices = []
    for code, native in sorted(labels.items()):
        current = ' aria-current="page"' if locale == code and not entry else ""
        choices.append(
            f'<li><a href="/{slug}/{code}/privacy.html" data-locale="{code}" hreflang="{tag_for(code)}" '
            f'lang="{tag_for(code)}" dir="auto"{current}>{escape(native["languageName"])}</a></li>'
        )
    menu = "\n".join(choices)
    script = '  <script src="/apps/support-language.js" defer></script>\n' if entry else ""
    if body is None:
        body = paragraphs(slug, app, locale, copy, label)
    if app_path is None:
        app_path = "" if slug == "tight-spot" else f"/{slug}/"
    app_link = f'<a href="{escape(app_path)}">{escape(app["app"])}</a> · ' if app_path else ""
    support_label = f'{app["app"]} Support' if slug == "tight-spot" and locale.startswith("en-") else label["support"]
    family = f' data-support-family="{escape(language_family)}"' if language_family else ""
    return f"""<!doctype html>
<html lang="{tag_for(locale)}" dir="{direction}"{family}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{entry_url}">
{alternatives}
  <link rel="stylesheet" href="/spin-sprout/support.css">
  <link rel="stylesheet" href="/apps/game-privacy.css">
{script}</head>
<body>
<main>
<h1>{heading}</h1>
<details class="support-languages">
  <summary>{escape(label["language"])} · <span dir="auto">{escape(label["languageName"])}</span></summary>
  <nav aria-label="{escape(label["language"])}"><ul>
{menu}
  </ul></nav>
</details>
{body}
<p>{app_link}<a href="{support_url}">{escape(support_label)}</a></p>
</main>
</body>
</html>
"""


def build(*, check=False):
    games = json.loads((ASSETS / "game-privacy-settings.json").read_text(encoding="utf-8"))
    copy = read_copy()
    for slug, config in games.items():
        directory = ROOT / slug
        labels = json.loads((directory / "support-labels.json").read_text(encoding="utf-8"))["locales"]
        if len(labels) != 50 or copy.keys() != {locale for locale in labels if not locale.startswith("en-")}:
            raise ValueError(f"Privacy policy language coverage does not match support for {slug}")
        pages = {directory / locale / "privacy.html": page(slug, config, locale, labels, copy.get(locale))
                 for locale in labels}
        landing = page(slug, config, "en-US", labels, None, entry=True)
        pages[directory / "privacy.html"] = landing
        if alias := config.get("legacyPath"):
            pages[ROOT / alias] = landing
        for path, content in pages.items():
            if check:
                if not path.is_file() or path.read_text(encoding="utf-8") != content:
                    raise ValueError(f"Outdated policy: {path.relative_to(ROOT)}")
            else:
                path.write_text(content, encoding="utf-8")
        print(f"Verified {len(labels)} policy locales and {len(pages) - len(labels)} existing URLs for {slug}.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
