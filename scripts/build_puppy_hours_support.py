from csv import DictReader
import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "puppy-hours"
PUBLIC_URL = "https://apportico.com/puppy-hours/"
DEFAULT_PATH = "support.html"
PRIVACY_PATH = "privacy.html"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
GUIDE_FIELDS = {
    "block": {"settings", "focus", "block", "screen"},
    "friends": {"settings", "focus", "friends", "host", "join", "leave", "close"},
    "plus": {"plusName", "settings", "restore"},
    "backup": {"settings", "data", "export", "import"},
    "contact": set(),
}


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in rows}
    if len(guides) != len(rows) or any(set(row) != GUIDE_FIELDS.keys() for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Puppy Hours support guides")
    for locale, row in guides.items():
        for key, required in GUIDE_FIELDS.items():
            fields = {name for _, name, _, _ in Formatter().parse(row[key]) if name is not None}
            if fields != required or not row[key].strip():
                raise ValueError(f"Incomplete Puppy Hours support copy in {locale}: {key}")
    return guides | {locale: guides["en-US"] for locale in REGIONAL_ENGLISH}


def page(locale, guide, labels, *, fallback=False):
    label = labels[locale]
    sections = [
        (label["block"], (guide["block"].format_map(label), label["minimumCountdown"])),
        (label["friends"], (guide["friends"].format_map(label),)),
        (label["plusName"], (guide["plus"].format_map(label),)),
        (label["data"], (guide["backup"].format_map(label),)),
    ]
    mac = label | label["mac"]
    for section, heading in (("friends", "friends"), ("plus", "plusName"), ("backup", "data")):
        if GUIDE_FIELDS[section] & label["mac"].keys():
            sections.append((f'Mac · {mac[heading]}', (guide[section].format_map(mac),)))
    return support_page(
        locale, labels, "Puppy Hours", PUBLIC_URL, sections, guide["contact"],
        default_path=DEFAULT_PATH, privacy_path=f"{locale}/privacy.html", privacy_in_english=False, fallback=fallback,
    )


def build(*, check=False):
    guides = read_guides()
    label_record = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = label_record["locales"]
    if len(guides) != 50 or guides.keys() != labels.keys():
        raise ValueError("Puppy Hours support guides and labels must cover the same 50 listing locales")
    required = {key for platform in label_record["runtimeKeys"].values() for key in platform}
    required |= {"support", "privacy", "language", "languageName", "contact"}
    if any(set(row) != required | {"mac"} or not all(row[key] for key in required)
           or not row["mac"].keys() <= label_record["runtimeKeys"]["all"].keys()
           or not all(row["mac"].values()) for row in labels.values()):
        raise ValueError("Missing or unexpected translated Puppy Hours labels")
    for asset in (DIRECTORY / PRIVACY_PATH, ROOT / "apps/support-language.js",
                  ROOT / "spin-sprout/support.css"):
        if not asset.is_file():
            raise ValueError(f"Missing support asset: {asset.relative_to(ROOT)}")
    pages = {DIRECTORY / path_for(locale): page(locale, guide, labels) for locale, guide in guides.items()}
    pages[DIRECTORY / DEFAULT_PATH] = page("en-US", guides["en-US"], labels, fallback=True)
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Puppy Hours support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(guides)} Puppy Hours locale pages and the original support URL.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
