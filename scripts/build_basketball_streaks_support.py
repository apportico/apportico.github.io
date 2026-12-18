from csv import DictReader
import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "basketball-streaks"
PUBLIC_URL = "https://apportico.com/basketball-streaks/"
TERMS = "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
GUIDE_FIELDS = {
    "shoot": {"guide", "retry"},
    "sound": {"levels", "music", "effects"},
    "purchase": {"levels", "restore", "full"},
    "records": {"records", "leaderboards", "achievements"},
    "contact": set(),
}


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        source = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in source}
    if len(guides) != len(source) or any(row.keys() != GUIDE_FIELDS.keys() for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Basketball Streaks guides")
    for locale, row in guides.items():
        for key, required in GUIDE_FIELDS.items():
            fields = {name for _, name, _, _ in Formatter().parse(row[key]) if name is not None}
            if fields != required or not row[key].strip():
                raise ValueError(f"Incomplete Basketball Streaks support copy in {locale}: {key}")
    return guides | {code: guides["en-US"] for code in REGIONAL_ENGLISH}


def local_page(locale, guide, labels, *, fallback=False):
    label = labels[locale]
    sections = [
        (label["shoot"], (guide["shoot"].format_map(label),)),
        (label["effects"], (guide["sound"].format_map(label),)),
        (label["full"], (guide["purchase"].format_map(label),)),
        ("Game Center", (guide["records"].format_map(label),)),
    ]
    return support_page(
        locale, labels, "Basketball Streaks", PUBLIC_URL, sections, guide["contact"],
        privacy_path=f"{locale}/privacy.html", privacy_in_english=False,
        app_path="../apps/basketball-streaks/", footer_links=((TERMS, label["terms"]),), fallback=fallback,
    )


def build(*, check=False):
    guides = read_guides()
    source = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = source["locales"]
    required = source["runtimeKeys"].keys() | {"support", "privacy", "language", "languageName", "contact"}
    if len(guides) != 50 or guides.keys() != labels.keys() or any(row.keys() != required for row in labels.values()):
        raise ValueError("Basketball Streaks guides and labels must cover the same 50 listing locales")
    for asset in (DIRECTORY / "privacy.html", ROOT / "apps/basketball-streaks/index.html",
                  ROOT / "apps/support-language.js", ROOT / "spin-sprout/support.css"):
        if not asset.is_file():
            raise ValueError(f"Missing support asset: {asset.relative_to(ROOT)}")
    pages = {DIRECTORY / path_for(code): local_page(code, guide, labels) for code, guide in guides.items()}
    pages[DIRECTORY / "support.html"] = local_page("en-US", guides["en-US"], labels, fallback=True)
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Basketball Streaks support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(guides)} Basketball Streaks locale pages and the existing Support URL.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
