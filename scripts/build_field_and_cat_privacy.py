from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys

from build_field_atlas_support import APP, read_copy, read_labels
from build_game_privacy import page
from locale_support import RTL


ROOT = Path(__file__).resolve().parents[1]
ENGLISH = {"en-AU", "en-CA", "en-GB", "en-US"}
_FIELDS = (
    "catProgress", "catSharing", "catWebsite",
)
APPLE = "https://www.apple.com/legal/privacy/"
EMAIL = "mailto:daniele@duck.com"


def stampbound_body(locale, copy, label):
    row = {key: escape(text.format_map(label)) for key, text in copy[locale].items()}
    names = [escape(label["privacy"]), "Apple"] if locale in RTL else ["Apple", escape(label["privacy"])]
    apple = f'<a href="{APPLE}" hreflang="en">{" · ".join(names)}</a>'
    contact = f'<a href="{EMAIL}" dir="ltr">daniele@duck.com</a>'
    return "\n".join((
        f"<p>{row['p_intro']}</p>",
        f"<h2>{row['p_photos_h']}</h2>", f"<p>{row['p_photos']}</p>", f"<p>{row['p_access']}</p>",
        f"<h2>{row['p_journal_h']}</h2>", f"<p>{row['p_journal']}</p>", f"<p>{row['p_share']}</p>",
        f"<h2>{row['p_location_h']}</h2>", f"<p>{row['p_location']}</p>",
        f"<h2>{row['p_icloud_h']}</h2>", f"<p>{row['p_icloud']}</p>",
        f"<h2>{row['p_purchases_h']}</h2>", f"<p>{row['p_purchases']}</p>",
        f"<h2>{row['p_game_h']}</h2>", f"<p>{row['p_game']}</p>", f"<p>{apple}</p>",
        f"<h2>{escape(label['support'])}</h2>", f"<p>{row['p_contact']} {contact}</p>",
    ))


def every_cat_body(source, label):
    contact = f' <a href="{EMAIL}?subject=Every%20Cat%20privacy">{escape(label["contact"])}</a>'

    def p(value, suffix=""):
        return f"<p>{escape(value.format_map(label))}{suffix}</p>"

    return "\n".join((p(label["progress"]), p(source["catProgress"]), f"<h2>{escape(label['purchases'])}</h2>",
                      p(label["sharing"]), p(source["catSharing"]), f"<h2>{escape(label['support'])}</h2>",
                      p(source["catWebsite"], contact), "<footer>© 2026 Daniele Zanni</footer>"))


def write(path, html, check):
    if check:
        if not path.is_file() or path.read_text(encoding="utf-8") != html:
            raise ValueError(f"Outdated privacy page: {path.relative_to(ROOT)}")
    else:
        path.write_text(html, encoding="utf-8")


def build_stampbound(check):
    copy, labels = read_copy(), read_labels()
    if len(labels) != 50 or copy.keys() != labels.keys():
        raise ValueError("Incorrect privacy locale set for field-atlas")
    base, app = ROOT / "field-atlas", {"app": APP}
    write(base / "privacy.html", page("field-atlas", app, "en-US", labels, None, entry=True, app_path="",
                                      body=stampbound_body("en-US", copy, labels["en-US"])), check)
    for locale, label in labels.items():
        write(base / locale / "privacy.html", page("field-atlas", app, locale, labels, None, app_path="",
                                                   body=stampbound_body(locale, copy, label)), check)
    print(f"Verified all {len(labels)} privacy locales and existing policy URLs for field-atlas.")


def build_every_cat(check):
    assets, base = ROOT / "apps", ROOT / "every-cat"
    app = json.loads((assets / "field-cat-policy-originals.json").read_text(encoding="utf-8"))["every-cat"]
    with (assets / "field-cat-policy-copy.tsv").open(encoding="utf-8", newline="") as stream:
        entries = list(DictReader(stream, delimiter="\t"))
    copies = {entry.pop("locale"): entry for entry in entries}
    if len(copies) != len(entries) or any(set(entry) != set(_FIELDS) or not all(entry.values()) for entry in copies.values()):
        raise ValueError("Missing or duplicate policy translation")
    labels = json.loads((base / "support-labels.json").read_text(encoding="utf-8"))["locales"]
    if len(labels) != 50 or set(copies) != labels.keys() - ENGLISH:
        raise ValueError("Incorrect privacy locale set for every-cat")
    write(base / "privacy.html", page("every-cat", app, "en-US", labels, None, entry=True, app_path=""), check)
    spanish = "\n".join(app["spanishPolicy"])
    for locale, label in labels.items():
        body = None if locale in ENGLISH else spanish if locale == "es-MX" else every_cat_body(copies[locale], label)
        write(base / locale / "privacy.html", page("every-cat", app, locale, labels, None, body=body, app_path=""), check)
    write(base / "es/privacy.html",
          page("every-cat", app, "es-MX", labels, None, body=spanish, entry=True,
               entry_path="es/privacy.html", support_locale="es", support_path="", app_path="", language_family="es"),
          check)
    print(f"Verified all {len(labels)} privacy locales and existing policy URLs for every-cat.")


def build(*, check=False):
    build_stampbound(check)
    build_every_cat(check)


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
