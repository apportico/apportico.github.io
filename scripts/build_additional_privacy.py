from csv import DictReader
from html import escape
import json
from pathlib import Path
import re
import sys

from build_flag_detective_support import read_copy as flag_support_copy
from build_game_privacy import page


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "apps"
APPLE = "https://www.apple.com/legal/privacy/"
GAME_CENTER = "https://www.apple.com/legal/privacy/data/en/game-center/"
MIGRATED = {"counterlift": "Counterlift", "rain-garden": "Rain Garden"}
NEW = {"flag-detective": "Flag Detective", "midnight-bakery": "Midnight Bakery"}
DISTINCT = {"es-MX", "fr-CA", "pt-BR", "pt-PT", "zh-Hans", "zh-Hant"}


def labels_for(slug):
    if slug in MIGRATED:
        slug = "midnight-bakery"
    labels = json.loads((ROOT / slug / "support-labels.json").read_text(encoding="utf-8"))["locales"]
    if slug == "flag-detective":
        names = flag_support_copy()
        labels = {locale: label | {"languageName": names[locale]["language"]} for locale, label in labels.items()}
    return labels


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    results = {row.pop("locale"): row for row in rows}
    if len(results) != len(rows) or any(not all(row.values()) for row in results.values()):
        raise ValueError(f"Duplicate locale or incomplete copy in {path.name}")
    return results


def runtime_code(locale):
    if locale == "no":
        return "nb"
    return locale if locale in DISTINCT else locale.split("-", 1)[0]


def existing_body(html):
    match = re.search(r"<main(?:\s[^>]*)?>(.*?)</main>", html, flags=re.S)
    if not match:
        raise ValueError("Missing source policy body")
    body, count = re.subn(r"<h1[^>]*>[^<]+</h1>", "", match[1], count=1)
    if count != 1:
        raise ValueError("Unexpected source policy heading")
    body, count = re.subn(r'<p>\s*<a href="support\.html"[^>]*>[^<]+</a>\s*</p>', "", body, count=1)
    if count != 1:
        raise ValueError("Unexpected source policy support link")
    return body.strip()


def migrated(slug, app, entry_sources):
    labels = labels_for(slug)
    directory = ROOT / slug
    publish = "en/privacy.html" if slug == "rain-garden" else "privacy.html"
    config = {"app": app}
    files = {}
    expected_sources = {runtime_code(locale) for locale in labels}
    if len(labels) != 50 or len(expected_sources) != 47:
        raise ValueError("Expected 50 listing locales and 47 existing localized policies")
    for locale in sorted(labels):
        code = runtime_code(locale)
        original_path = f"{code}/privacy.html"
        if locale == code:
            if not (directory / original_path).is_file():
                raise ValueError(f"Missing source policy for {slug}/{locale}")
            continue
        original = entry_sources.get(original_path)
        if original is None:
            original = (directory / original_path).read_text(encoding="utf-8")
        body = existing_body(original)
        if not body or f'lang="{code}"' not in original:
            raise ValueError(f"Missing localized policy for {slug}/{code}")
        files[directory / locale / "privacy.html"] = page(slug, config, locale, labels, None, body=body,
                                                        support_locale=code, default_policy_path=publish)
    for entry, original in entry_sources.items():
        body = existing_body(original)
        files[directory / entry] = page(slug, config, "en-US", labels, None, entry=True, body=body,
                                       support_locale="en", default_policy_path=publish, entry_path=entry)
    return files


def translated_body(slug, row, support, privacy_label):
    mail = "mailto:daniele@duck.com?subject="
    if slug == "flag-detective":
        center_link = f'<a href="{GAME_CENTER}" hreflang="en">Game Center · {escape(privacy_label)}</a>'
        contact = f'<a href="{mail}Flag%20Detective%20privacy" dir="ltr">daniele@duck.com</a>'
        contents = [
            escape(row["flag_local"]),
            f'{escape(row["flag_center"])} {center_link}',
            escape(row["flag_purchase"]),
            f'{escape(row["flag_site"])} {escape(support)} {contact}',
        ]
    else:
        apple_link = f'<a href="{APPLE}" hreflang="en">Apple · {escape(privacy_label)}</a>'
        contact = f'<a href="{mail}Midnight%20Bakery%20privacy" dir="ltr">daniele@duck.com</a>'
        contents = [escape(row["bakery_intro"]), escape(row["bakery_local"]),
                    f'{escape(row["bakery_apple"])} {apple_link}', contact]
    return "\n".join(f"<p>{paragraph}</p>" for paragraph in contents)


def translated(slug, app, english, copy, contacts):
    labels = labels_for(slug)
    config = {"app": app, "englishPolicy": english}
    directory = ROOT / slug
    support_path = "index.html" if slug == "flag-detective" else "support.html"
    if len(labels) != 50 or copy.keys() != {locale for locale in labels if not locale.startswith("en-")}:
        raise ValueError(f"Incomplete translated policy for {slug}")
    files = {}
    for locale, label in labels.items():
        body = translated_body(slug, copy[locale], contacts[locale]["support"], label["privacy"]) if locale in copy else None
        files[directory / locale / "privacy.html"] = page(slug, config, locale, labels, None, body=body, support_path=support_path)
    files[directory / "privacy.html"] = page(slug, config, "en-US", labels, None, entry=True, support_path=support_path)
    return files


def build(*, check=False):
    sources = json.loads((ASSETS / "additional-privacy-originals.json").read_text(encoding="utf-8"))
    copy = read_tsv(ASSETS / "flag-and-bakery-privacy.tsv")
    contacts = read_tsv(ASSETS / "game-privacy-copy.tsv")
    pages = {}
    for slug, name in NEW.items():
        pages.update(translated(slug, name, sources[slug], copy, contacts))
    for slug, name in MIGRATED.items():
        pages.update(migrated(slug, name, sources[slug]))
    for path, html in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != html:
                raise ValueError(f"Outdated privacy page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(html, encoding="utf-8")
    print(f"Verified {len(pages)} generated policy pages and existing entry points for four apps.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
