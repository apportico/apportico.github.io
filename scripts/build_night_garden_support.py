from csv import DictReader
import json
from pathlib import Path
from string import Formatter
import sys

from build_night_garden_privacy import pages as privacy_pages
from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "night-garden"
PUBLIC_URL = "https://apportico.com/night-garden/"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
GUIDE_FIELDS = {
    "reminders": {"tools", "reminders"},
    "backup": {"settings", "data", "export", "import"},
    "restore": {"restore"},
    "contact": set(),
}


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in rows}
    if len(guides) != len(rows) or any(set(row) != GUIDE_FIELDS.keys() for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Night Garden support guides")
    for locale, row in guides.items():
        for key, required in GUIDE_FIELDS.items():
            value = row[key]
            fields = {name for _, name, _, _ in Formatter().parse(value) if name is not None}
            if fields != required or not value.strip():
                raise ValueError(f"Incomplete Night Garden support copy in {locale}: {key}")
    return guides | {locale: guides["en-US"] for locale in REGIONAL_ENGLISH}


def page(locale, guide, labels, *, fallback=False):
    label = labels[locale]
    sections = [
        (f'iPhone · iPad · {label["reminders"]}', (guide["reminders"].format_map(label), label["notificationPrivacy"])),
        (label["widget"], (label["widgetHold"], label["widgetSelect"], label["widgetAdd"])),
        (label["data"], (guide["backup"].format_map(label), label["syncPrivacy"])),
        ("Game Center", (f'{label["milestones"]} → Game Center → {label["join"]}', label["discoveryPrivacy"])),
        (f'Apple TV · {label["restore"]}', (guide["restore"].format_map(label), label["tvBilling"])),
    ]
    return support_page(
        locale, labels, "Night Garden", PUBLIC_URL, sections, guide["contact"],
        fallback=fallback, privacy_path=f"{locale}/privacy.html", privacy_in_english=False,
    )


def build(*, check=False):
    guides = read_guides()
    record = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = record["locales"]
    if len(guides) != 50 or guides.keys() != labels.keys():
        raise ValueError("Night Garden support guides and labels must cover the same 50 listing locales")
    required = {key for platform in record["runtimeKeys"].values() for key in platform}
    required |= {"support", "privacy", "language", "languageName", "contact"}
    if any(set(row) != required or not all(row.values()) for row in labels.values()):
        raise ValueError("Missing localized Night Garden labels")
    for asset in (DIRECTORY / "privacy.html", ROOT / "apps/support-language.js", ROOT / "spin-sprout/support.css"):
        if not asset.is_file():
            raise ValueError(f"Missing support asset: {asset.relative_to(ROOT)}")
    pages = {DIRECTORY / path_for(locale): page(locale, guide, labels) for locale, guide in guides.items()}
    pages[DIRECTORY / "support.html"] = page("en-US", guides["en-US"], labels, fallback=True)
    pages.update(privacy_pages(labels))
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Night Garden support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(guides)} Night Garden support and privacy pairs and their original URLs.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
