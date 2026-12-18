from csv import DictReader
import json
from pathlib import Path
from string import Formatter
import sys

from locale_support import path_for, support_page


ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "candle-gremlins"
PUBLIC_URL = "https://apportico.com/candle-gremlins/"
DEFAULT_PATH = "support.html"
PRIVACY_PATH = "privacy.html"
REGIONAL_ENGLISH = ("en-AU", "en-CA", "en-GB")
GUIDE_FIELDS = {"purchase": {"rooms"}, "progress": set(), "legacy": set(), "contact": set()}
ALIAS = ROOT / "pocket-poltergeist/support.html"
ALIAS_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="0; url=../candle-gremlins/support.html">
  <link rel="canonical" href="https://apportico.com/candle-gremlins/support.html">
  <title>Candle Gremlins support</title>
</head>
<body><main><a href="../candle-gremlins/support.html">Candle Gremlins support</a></main></body>
</html>
"""


def read_guides():
    with (DIRECTORY / "support-copy.tsv").open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream, delimiter="\t"))
    guides = {row.pop("locale"): row for row in rows}
    if len(guides) != len(rows) or any(set(row) != GUIDE_FIELDS.keys() for row in guides.values()):
        raise ValueError("Missing, duplicate, or malformed Candle Gremlins support guides")
    for locale, row in guides.items():
        for key, required in GUIDE_FIELDS.items():
            fields = {name for _, name, _, _ in Formatter().parse(row[key]) if name is not None}
            if fields != required or not row[key].strip():
                raise ValueError(f"Incomplete Candle Gremlins support copy in {locale}: {key}")
    return guides | {locale: guides["en-US"] for locale in REGIONAL_ENGLISH}


def page(locale, guide, labels, *, fallback=False):
    label = labels[locale]
    sections = [
        (label["restore"], (guide["purchase"].format_map(label),)),
        (label["achievements"], (guide["progress"],)),
        ("iPhone · iPad 1.0", (guide["legacy"],)),
    ]
    return support_page(
        locale, labels, "Candle Gremlins", PUBLIC_URL, sections, guide["contact"],
        default_path=DEFAULT_PATH, privacy_path=f"{locale}/privacy.html", privacy_in_english=False,
        app_path="index.html", fallback=fallback,
    )


def build(*, check=False):
    guides = read_guides()
    label_record = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))
    labels = label_record["locales"]
    if len(guides) != 50 or guides.keys() != labels.keys():
        raise ValueError("Candle Gremlins support guides and labels must cover the same 50 listing locales")
    required = {key for platform in label_record["runtimeKeys"].values() for key in platform}
    required |= {"support", "privacy", "language", "languageName", "contact"}
    if any(set(row) != required or not all(row.values()) for row in labels.values()):
        raise ValueError("Missing translated Candle Gremlins labels")
    for asset in (DIRECTORY / PRIVACY_PATH, DIRECTORY / "index.html", ROOT / "apps/support-language.js",
                  ROOT / "spin-sprout/support.css"):
        if not asset.is_file():
            raise ValueError(f"Missing support asset: {asset.relative_to(ROOT)}")
    pages = {DIRECTORY / path_for(locale): page(locale, guide, labels) for locale, guide in guides.items()}
    pages[DIRECTORY / DEFAULT_PATH] = page("en-US", guides["en-US"], labels, fallback=True)
    pages[ALIAS] = ALIAS_PAGE
    for path, content in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Outdated Candle Gremlins support page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content, encoding="utf-8")
    print(f"Verified {len(guides)} Candle Gremlins locale pages and the original support URL.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
