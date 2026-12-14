from csv import DictReader
import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "every-cat"
PUBLIC_URL = "https://apportico.com/every-cat/"
SPANISH = {"es-ES", "es-MX"}
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
GUIDE_FIELDS = {
    "offline": set(),
    "start": {"collections"},
    "restore": {"help", "restore"},
    "contact": set(),
}


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        source = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in source}
    if len(guides) != len(source) or any(row.keys() != GUIDE_FIELDS.keys() for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Every Cat guides")
    for locale, row in guides.items():
        for key, required in GUIDE_FIELDS.items():
            fields = {name for _, name, _, _ in Formatter().parse(row[key]) if name is not None}
            if fields != required or not row[key].strip():
                raise ValueError(f"Incomplete Every Cat support copy in {locale}: {key}")
    return guides | {code: guides["en-US"] for code in REGIONAL_ENGLISH}


def local_page(locale, guide, labels, *, fallback=False, legacy_spanish=False):
    label = labels[locale]
    spanish = locale in SPANISH
    sections = [
        (label["play"], (guide["start"].format_map(label), label["color"], label["hard"], label["views"], guide["offline"])),
        (label["purchases"], (label["offer"], guide["restore"].format_map(label))),
        (label["privacy"], (label["progress"], label["sharing"])),
    ]
    return support_page(
        locale, labels, "Every Cat", PUBLIC_URL, sections, guide["contact"],
        default_path="", privacy_path="es/privacy.html" if spanish else "privacy.html",
        privacy_in_english=not spanish, copyright_text="© 2026 Daniele Zanni",
        fallback=fallback, entry_path="es/" if legacy_spanish else None,
        language_family="es" if legacy_spanish else None,
    )


def build(*, check=False):
    guides = read_guides()
    source = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = source["locales"]
    shell = {"support", "privacy", "language", "languageName", "contact"}
    required = source["runtimeKeys"].keys() | shell
    if len(guides) != 50 or guides.keys() != labels.keys() or any(row.keys() != required or not all(row.values()) for row in labels.values()):
        raise ValueError("Every Cat guides and labels must cover the same 50 listing locales")
    for asset in (DIRECTORY / "privacy.html", DIRECTORY / "es/privacy.html",
                  ROOT / "apps/support-language.js", ROOT / "spin-sprout/support.css"):
        if not asset.is_file():
            raise ValueError(f"Missing support asset: {asset.relative_to(ROOT)}")
    pages = {DIRECTORY / path_for(code): local_page(code, guide, labels) for code, guide in guides.items()}
    pages[DIRECTORY / "index.html"] = local_page("en-US", guides["en-US"], labels, fallback=True)
    pages[DIRECTORY / "es/index.html"] = local_page("es-ES", guides["es-ES"], labels, fallback=True, legacy_spanish=True)
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Every Cat support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(guides)} Every Cat locale pages and both existing Support URLs.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
