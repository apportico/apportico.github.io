"""Support and privacy pages. `--import <web-texts-translated.json>` refreshes dinosaur-coloring/copy.json from the app; `--check` verifies the pages."""
from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys

from build_field_and_cat_privacy import EMAIL, write
from build_game_privacy import page
from locale_support import path_for, support_page

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dinosaur-coloring"
APP = "Dinosaur Coloring by Number"
URL = "https://apportico.com/dinosaur-coloring/"
CATALOG = {"ar-SA": "ar", "bn-BD": "bn", "de-DE": "de", "es-ES": "es", "fr-FR": "fr", "gu-IN": "gu", "kn-IN": "kn",
           "ml-IN": "ml", "mr-IN": "mr", "nl-NL": "nl", "no": "nb", "or-IN": "or", "pa-IN": "pa", "sl-SI": "sl",
           "ta-IN": "ta", "te-IN": "te", "ur-PK": "ur"}
KEYS = {"play1": "index.3", "play2": "index.4", "play3": "index.5", "play4": "index.6", "play5": "index.7", "once": "index.9", "restore": "index.10",
        "refunds": "index.11", "progress": "index.13", "apple": "index.14", "contact": "index.16", "local": "privacy.18", "sharing": "privacy.19"}
WEBSITE = ("The website is hosted by GitHub Pages. GitHub may process technical information to deliver and protect the website. "
           "If you email me, I use your message and contact information to respond and troubleshoot.")
BRITISH = {"coloring": "colouring", "colored": "coloured", "colors": "colours", "color": "colour"}


def text_for(locale, text):
    if locale in ("en-AU", "en-CA", "en-GB"):
        for american, british in BRITISH.items():
            text = text.replace(american, british)
    return text


def import_copy(path, locales):
    texts = json.loads(Path(path).read_text(encoding="utf-8"))
    english = next(iter(texts.values()))
    copy = {}
    for locale in locales:
        language = CATALOG.get(locale, locale)
        copy[locale] = {name: text_for(locale, english[key]["source"]) if locale.startswith("en-") else texts[language][key]["text"]
                        for name, key in KEYS.items()}
    BASE.mkdir(exist_ok=True)
    (BASE / "copy.json").write_text(json.dumps(copy, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def read_table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return {row.pop("locale"): row for row in DictReader(stream, delimiter="\t")}


def build(check):
    labels = json.loads((ROOT / "every-cat/support-labels.json").read_text(encoding="utf-8"))["locales"]
    if "--import" in sys.argv:
        import_copy(sys.argv[sys.argv.index("--import") + 1], labels)
    copy = json.loads((BASE / "copy.json").read_text(encoding="utf-8"))
    policies = read_table(ROOT / "apps/field-cat-policy-copy.tsv")
    if len(copy) != 50 or copy.keys() != labels.keys():
        raise ValueError("Dinosaur Coloring by Number pages must cover the 50 listing locales")

    def support(locale, fallback=False):
        row, label = copy[locale], labels[locale]
        sections = [(label["play"], [row[f"play{n}"] for n in range(1, 6)]),
                    (label["purchases"], [row[k] for k in ("once", "restore", "refunds")]),
                    (label["privacy"], [row["progress"], row["apple"]])]
        return support_page(locale, labels, APP, URL, sections, row["contact"], default_path="",
                            privacy_path=f"{locale}/privacy.html", privacy_in_english=False,
                            copyright_text="© 2027 Daniele Zanni", fallback=fallback)

    def policy(locale, entry=False):
        row, label = copy[locale], labels[locale]
        website = WEBSITE if locale.startswith("en-") else policies[locale]["catWebsite"]
        contact = f' <a href="{EMAIL}?subject=Dinosaur%20Coloring%20by%20Number%20privacy">{escape(label["contact"])}</a>'
        body = "\n".join((f"<p>{escape(row['progress'])}</p>", f"<p>{escape(row['local'])}</p>",
                          f"<h2>{escape(label['purchases'])}</h2>", f"<p>{escape(row['apple'])}</p>",
                          f"<p>{escape(row['sharing'])}</p>", f"<h2>{escape(label['support'])}</h2>",
                          f"<p>{escape(website)}{contact}</p>", "<footer>© 2027 Daniele Zanni</footer>"))
        return page("dinosaur-coloring", {"app": APP}, locale, labels, None, entry=entry, body=body, app_path="")

    for locale in labels:
        (BASE / locale).mkdir(exist_ok=True)
        write(BASE / path_for(locale), support(locale), check)
        write(BASE / locale / "privacy.html", policy(locale), check)
    write(BASE / "index.html", support("en-US", fallback=True), check)
    write(BASE / "privacy.html", policy("en-US", entry=True), check)
    print(f"Verified {len(labels)} Dinosaur Coloring by Number support and privacy locales.")


if __name__ == "__main__":
    build("--check" in sys.argv)
