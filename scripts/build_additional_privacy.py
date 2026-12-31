from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys

from build_flag_detective_support import read_copy as flag_support_copy
from build_game_privacy import page


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "apps"
GAME_CENTER = "https://www.apple.com/legal/privacy/data/en/game-center/"
NEW = {"flag-detective": "Flag Detective"}


def labels_for(slug):
    source = ROOT / slug / "support-labels.json"
    labels = json.loads(source.read_text(encoding="utf-8"))["locales"]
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


def translated_body(slug, row, support, privacy_label):
    mail = "mailto:daniele@duck.com?subject="
    center_link = f'<a href="{GAME_CENTER}" hreflang="en">Game Center · {escape(privacy_label)}</a>'
    contact = f'<a href="{mail}Flag%20Detective%20privacy" dir="ltr">daniele@duck.com</a>'
    contents = [
        escape(row["flag_local"]),
        f'{escape(row["flag_center"])} {center_link}',
        escape(row["flag_purchase"]),
        f'{escape(row["flag_site"])} {escape(support)} {contact}',
    ]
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
    copy = read_tsv(ASSETS / "flag-detective-privacy.tsv")
    contacts = read_tsv(ASSETS / "game-privacy-copy.tsv")
    pages = {}
    for slug, name in NEW.items():
        pages.update(translated(slug, name, sources[slug], copy, contacts))
    for path, html in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != html:
                raise ValueError(f"Outdated privacy page: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(html, encoding="utf-8")
    print(f"Verified {len(pages)} generated Flag Detective policy pages.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
