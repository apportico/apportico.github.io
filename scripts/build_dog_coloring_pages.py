"""Support and privacy pages. `--import <Localizable.xcstrings>` refreshes dog-coloring/copy.json from the app; `--check` verifies the pages."""
from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys

from build_field_and_cat_privacy import EMAIL, write
from build_game_privacy import page
from locale_support import path_for, support_page

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "dog-coloring"
APP = "Dog Coloring Book"
URL = "https://apportico.com/dog-coloring/"
CATALOG = {"ar-SA": "ar", "bn-BD": "bn", "de-DE": "de", "es-ES": "es", "fr-FR": "fr", "gu-IN": "gu", "kn-IN": "kn",
           "ml-IN": "ml", "mr-IN": "mr", "nl-NL": "nl", "no": "nb", "or-IN": "or", "pa-IN": "pa", "sl-SI": "sl",
           "ta-IN": "ta", "te-IN": "te", "ur-PK": "ur"}
KEYS = {
    "color": "Pick a numbered color. With Pastel, rub your finger over the matching regions. With Tap, touch a region to fill it.",
    "zoom": "Use two fingers to zoom and move around, or tap Find region to locate the next spot.",
    "hard": "In Hard mode, find matching numbers without highlights or the Find region button.",
    "compare": "Drag the small round picture under a painting to compare it with the finished version. A surprise drawing reveals its colors when you finish.",
    "offline": "All %lld paintings are already on your device.",
    "once": "No. This is a one-time purchase.",
    "restore": "Use the same Apple Account and tap Restore Purchases.",
    "refunds": "Apple reviews refund requests.",
    "progress": "The app saves coloring progress on this device. It has no account, ads, tracking, or analytics.",
    "apple": "Apple handles purchases and restore requests. Your device backup settings control whether app data is backed up. You choose whether and where to share a painting or replay.",
}
ONCE = "This one-time purchase grants a license to access the drawings."
ENGLISH_POLICY = {
    "catProgress": "The app does not send your coloring progress or drawings to us. Deleting the app removes its local progress from that device.",
    "catSharing": "We do not receive your payment details. When you choose to share a drawing or replay, iOS sends it to the destination you choose. That destination’s privacy policy applies.",
    "catWebsite": "The website is hosted by GitHub Pages. GitHub may process technical information to deliver and protect the website. If you email us, we use your message and contact information to respond and troubleshoot.",
}
BRITISH = {"coloring": "colouring", "colors": "colours", "color": "colour"}


def text_for(locale, text):
    if locale in ("en-AU", "en-CA", "en-GB"):
        for american, british in BRITISH.items():
            text = text.replace(american, british)
    return text


def import_copy(path, locales):
    strings = json.loads(Path(path).read_text(encoding="utf-8"))["strings"]
    keys = KEYS | {"once": ONCE}
    copy = {}
    for locale in locales:
        language = "en" if locale.startswith("en-") else CATALOG.get(locale, locale)
        row = {}
        for name, key in keys.items():
            unit = strings[key].get("localizations", {}).get(language)
            if unit is None and language != "en":
                raise ValueError(f"No {language} text for {name}")
            value = unit["stringUnit"]["value"] if unit else key
            row[name] = text_for(locale, value.replace("%lld", "300"))
        copy[locale] = row
    (BASE / "copy.json").write_text(json.dumps(copy, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def read_table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return {row.pop("locale"): row for row in DictReader(stream, delimiter="\t")}


def build(check):
    labels = json.loads((ROOT / "every-cat/support-labels.json").read_text(encoding="utf-8"))["locales"]
    if "--import" in sys.argv:
        import_copy(sys.argv[sys.argv.index("--import") + 1], labels)
    copy = json.loads((BASE / "copy.json").read_text(encoding="utf-8"))
    guides = read_table(ROOT / "every-cat/support-copy.tsv")
    policies = read_table(ROOT / "apps/field-cat-policy-copy.tsv")
    if len(copy) != 50 or copy.keys() != labels.keys():
        raise ValueError("Dog Coloring Book pages must cover the 50 listing locales")

    def support(locale, fallback=False):
        row, label = copy[locale], labels[locale]
        sections = [(label["play"], [row[k] for k in ("color", "zoom", "hard", "compare", "offline")]),
                    (label["purchases"], [row[k] for k in ("once", "restore", "refunds")]),
                    (label["privacy"], [row["progress"], row["apple"]])]
        contact = guides["en-US" if locale.startswith("en-") else locale]["contact"]
        return support_page(locale, labels, APP, URL, sections, contact, default_path="",
                            privacy_path=f"{locale}/privacy.html", privacy_in_english=False,
                            copyright_text="© 2026 Daniele Zanni", fallback=fallback)

    def policy(locale, entry=False):
        row, label = copy[locale], labels[locale]
        web = {k: text_for(locale, v) for k, v in ENGLISH_POLICY.items()} if locale.startswith("en-") else policies[locale]
        contact = f' <a href="{EMAIL}?subject=Dog%20Coloring%20Book%20privacy">{escape(label["contact"])}</a>'
        body = "\n".join((f"<p>{escape(row['progress'])}</p>", f"<p>{escape(web['catProgress'])}</p>",
                          f"<h2>{escape(label['purchases'])}</h2>", f"<p>{escape(row['apple'])}</p>",
                          f"<p>{escape(web['catSharing'])}</p>", f"<h2>{escape(label['support'])}</h2>",
                          f"<p>{escape(web['catWebsite'])}{contact}</p>", "<footer>© 2026 Daniele Zanni</footer>"))
        return page("dog-coloring", {"app": APP}, locale, labels, None, entry=entry, body=body, app_path="")

    for locale in labels:
        (BASE / locale).mkdir(exist_ok=True)
        write(BASE / path_for(locale), support(locale), check)
        write(BASE / locale / "privacy.html", policy(locale), check)
    write(BASE / "index.html", support("en-US", fallback=True), check)
    write(BASE / "privacy.html", policy("en-US", entry=True), check)
    print(f"Verified {len(labels)} Dog Coloring Book support and privacy locales.")


if __name__ == "__main__":
    build("--check" in sys.argv)
