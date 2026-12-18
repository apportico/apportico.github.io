from csv import DictReader
import json
from pathlib import Path
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "last-fare"
PUBLIC_URL = "https://apportico.com/last-fare/"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
GUIDE_FIELDS = {"start", "play", "purchaseTitle", "purchase", "contact"}


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in rows}
    if len(guides) != len(rows) or any(set(row) != GUIDE_FIELDS for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Last Fare support guides")
    if any(not all(value and value.strip() for value in row.values()) for row in guides.values()):
        raise ValueError("Incomplete Last Fare support guide")
    return guides | {locale: guides["en-US"] for locale in REGIONAL_ENGLISH}


def page(locale, guide, labels, *, fallback=False):
    sections = [
        (labels[locale]["gameLanguageDisclosure"], ()),
        (guide["start"], (guide["play"],)),
        (guide["purchaseTitle"], (guide["purchase"],)),
    ]
    return support_page(locale, labels, "Last Fare", PUBLIC_URL, sections, guide["contact"],
                        privacy_path=f"{locale}/privacy.html", privacy_in_english=False, fallback=fallback)


def build(*, check=False):
    guides = read_guides()
    record = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = record["locales"]
    if len(guides) != 50 or guides.keys() != labels.keys():
        raise ValueError("Last Fare guides and labels must cover the same 50 listing locales")
    if record["bundleLanguage"] != "en" or any(not row["gameLanguageDisclosure"] for row in labels.values()):
        raise ValueError("Last Fare support guides must disclose the English game language")
    for locale, guide in guides.items():
        native = guide["play"] + " " + guide["purchase"]
        if not all(control in native for control in record["englishControlLabels"]):
            raise ValueError(f"Missing in-app English control label in {locale}")
    for asset in (DIRECTORY / "privacy.html", ROOT / "apps/support-language.js", ROOT / "spin-sprout/support.css"):
        if not asset.is_file():
            raise ValueError(f"Missing support asset: {asset.relative_to(ROOT)}")
    pages = {DIRECTORY / path_for(locale): page(locale, guide, labels) for locale, guide in guides.items()}
    pages[DIRECTORY / "support.html"] = page("en-US", guides["en-US"], labels, fallback=True)
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Last Fare support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(guides)} Last Fare locale pages and the original Support URL.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
