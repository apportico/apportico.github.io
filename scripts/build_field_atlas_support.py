from csv import DictReader
import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "field-atlas"
PUBLIC_URL = "https://apportico.com/field-atlas/"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
SECTIONS = {
    "journal": {"journal", "add"},
    "sync": {"settings", "export", "backup", "sync"},
    "purchase": {"settings", "map", "widgets", "restore"},
    "contact": set(),
}
HEADINGS = {"journal": "journal", "sync": "backup", "purchase": "restore"}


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
    sections = [(row[key], [guide[section].format_map(row)]) for section, key in HEADINGS.items()]
    return support_page(locale, labels, "Field Atlas", PUBLIC_URL, sections, guide["contact"],
                        privacy_path=f"{locale}/privacy.html", privacy_in_english=False, fallback=fallback)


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
