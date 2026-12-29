import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "field-atlas"
PUBLIC_URL = "https://apportico.com/field-atlas/"
APP = "Stampbound"
ENGLISH = ("en-AU", "en-CA", "en-GB", "en-US")
SUPPORT_SECTIONS = {
    "s_name_h": ("s_name",),
    "s_find_h": ("s_find", "s_find2"),
    "s_add_h": ("s_add",),
    "s_film_h": ("s_film",),
    "s_days_h": ("s_days",),
    "s_plan_h": ("s_plan", "s_restore", "s_cancel"),
    "s_sync_h": ("s_sync",),
}


def fields(text):
    return {field for _, field, _, _ in Formatter().parse(text) if field is not None}


def read_copy():
    copy = json.loads((DIRECTORY / "page-copy.json").read_text(encoding="utf-8"))
    english = copy["en-US"]
    for locale, row in copy.items():
        if row.keys() != english.keys():
            raise ValueError(f"Missing or unexpected Stampbound texts in {locale}")
        for key, text in row.items():
            if not text.strip() or fields(text) != fields(english[key]):
                raise ValueError(f"Missing text or in-app labels in {locale} {key}")
    return copy | {locale: english for locale in ENGLISH}


def read_labels():
    return json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))["locales"]


def page(locale, copy, labels, *, fallback=False):
    row = {key: text.format_map(labels[locale]) for key, text in copy[locale].items()}
    sections = [(row[heading], [row[key] for key in keys]) for heading, keys in SUPPORT_SECTIONS.items()]
    return support_page(locale, labels, APP, PUBLIC_URL, sections, row["s_contact"],
                        privacy_path=f"{locale}/privacy.html", privacy_in_english=False, fallback=fallback)


def build(*, check=False):
    copy, labels = read_copy(), read_labels()
    if len(copy) != 50 or copy.keys() != labels.keys():
        raise ValueError("Stampbound texts and labels must cover the same 50 listing locales")
    required = set().union(*(fields(text) for text in copy["en-US"].values())) | {
        "support", "privacy", "language", "languageName", "contact",
    }
    if any(set(row) != required or not all(row.values()) for row in labels.values()):
        raise ValueError("Missing translated Stampbound labels")
    if not (DIRECTORY / "privacy.html").is_file():
        raise ValueError("Missing Stampbound privacy policy")
    for shared_file in ("apps/support-language.js", "spin-sprout/support.css"):
        if not (ROOT / shared_file).is_file():
            raise ValueError(f"Missing shared support asset: {shared_file}")
    pages = {DIRECTORY / path_for(locale): page(locale, copy, labels) for locale in copy}
    pages[DIRECTORY / "support.html"] = page("en-US", copy, labels, fallback=True)
    for path, body in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != body:
                raise ValueError(f"Outdated Stampbound support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(body, encoding="utf-8")
    print(f"Verified {len(copy)} Stampbound locale pages and the fallback route.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
