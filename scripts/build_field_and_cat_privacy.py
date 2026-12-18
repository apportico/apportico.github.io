from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys

from build_game_privacy import page


ROOT = Path(__file__).resolve().parents[1]
APPS = ("field-atlas", "every-cat")
ENGLISH = {"en-AU", "en-CA", "en-GB", "en-US"}
_FIELDS = (
    "fieldIntro", "journal", "locationTitle", "location", "services", "fieldContact",
    "catProgress", "catSharing", "catWebsite",
)
APPLE = "https://www.apple.com/legal/privacy/"
EMAIL = "mailto:daniele@duck.com"


def translated_body(slug, source, label):
    def p(value, suffix=""):
        return f"<p>{escape(value.format_map(label))}{suffix}</p>"

    def h2(value):
        return f"<h2>{escape(value)}</h2>"

    if slug == "field-atlas":
        apple = f' <a href="{APPLE}">Apple · {escape(label["privacy"])}</a>'
        contact = f' <a href="{EMAIL}" dir="ltr">daniele@duck.com</a>'
        sections = (p(source["fieldIntro"]), h2(label["journal"]), p(source["journal"]),
                    h2(source["locationTitle"]), p(source["location"]), h2("iCloud · App Store · Game Center"),
                    p(source["services"], apple), h2(label["support"]), p(source["fieldContact"], contact))
    else:
        contact = f' <a href="{EMAIL}?subject=Every%20Cat%20privacy">{escape(label["contact"])}</a>'
        sections = (p(label["progress"]), p(source["catProgress"]), h2(label["purchases"]), p(label["sharing"]),
                    p(source["catSharing"]), h2(label["support"]), p(source["catWebsite"], contact),
                    "<footer>© 2026 Daniele Zanni</footer>")
    return "\n".join(sections)


def write(path, html, check):
    if check:
        if not path.is_file() or path.read_text(encoding="utf-8") != html:
            raise ValueError(f"Outdated privacy page: {path.relative_to(ROOT)}")
    else:
        path.write_text(html, encoding="utf-8")


def build(*, check=False):
    assets = ROOT / "apps"
    originals = json.loads((assets / "field-cat-policy-originals.json").read_text(encoding="utf-8"))
    with (assets / "field-cat-policy-copy.tsv").open(encoding="utf-8", newline="") as stream:
        entries = list(DictReader(stream, delimiter="\t"))
    copies = {entry.pop("locale"): entry for entry in entries}
    if len(copies) != len(entries) or any(set(entry) != set(_FIELDS) or not all(entry.values()) for entry in copies.values()):
        raise ValueError("Missing or duplicate policy translation")
    for slug in APPS:
        app = originals[slug]
        base = ROOT / slug
        labels = json.loads((base / "support-labels.json").read_text(encoding="utf-8"))["locales"]
        if len(labels) != 50 or set(copies) != labels.keys() - ENGLISH:
            raise ValueError(f"Incorrect privacy locale set for {slug}")
        write(base / "privacy.html", page(slug, app, "en-US", labels, None, entry=True, app_path=""), check)
        for locale, label in labels.items():
            if locale in ENGLISH:
                body = None
            elif slug == "every-cat" and locale == "es-MX":
                body = "\n".join(app["spanishPolicy"])
            else:
                body = translated_body(slug, copies[locale], label)
            path = base / locale / "privacy.html"
            write(path, page(slug, app, locale, labels, None, body=body, app_path=""), check)
        if slug == "every-cat":
            write(base / "es/privacy.html",
                  page(slug, app, "es-MX", labels, None, body="\n".join(app["spanishPolicy"]), entry=True,
                       entry_path="es/privacy.html", support_locale="es", support_path="", app_path="", language_family="es"),
                  check)
        print(f"Verified all {len(labels)} privacy locales and existing policy URLs for {slug}.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
