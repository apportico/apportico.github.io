from csv import DictReader
from html import escape
import json
from pathlib import Path
import sys

from build_game_privacy import page


DIRECTORY = Path(__file__).resolve().parents[1] / "puppy-hours"
ENGLISH = {"en-US", "en-AU", "en-CA", "en-GB"}
LOCALE_FIELDS = (
    "overview", "local", "permissions", "cloudHeading", "backup", "sync", "roomHeading", "room",
    "screen", "healthHeading", "health", "game", "purchaseHeading", "purchase", "contact", "age",
)
APPLE_PRIVACY = "https://www.apple.com/legal/privacy/"
CONTACT = "mailto:daniele@duck.com?subject=Puppy%20Hours%20privacy"


def localized_body(row, label):
    def paragraph(key, suffix=""):
        return f'<p>{escape(row[key].format_map(label))}{suffix}</p>'

    def heading(key):
        return f'<h2>{escape(row[key])}</h2>'

    apple_link = f' <a href="{APPLE_PRIVACY}">Apple · {escape(label["privacy"])}</a>'
    contact_link = f' <a href="{CONTACT}">{escape(label["contact"])}</a>'
    return "\n".join((
        paragraph("overview"), paragraph("age"),
        f'<h2>{escape(label["data"])}</h2>',
        paragraph("local"), paragraph("permissions"),
        heading("cloudHeading"), paragraph("backup"), paragraph("sync"),
        heading("roomHeading"), paragraph("room"),
        f'<h2>{escape(label["screen"])}</h2>', paragraph("screen"),
        heading("healthHeading"), paragraph("health"),
        "<h2>Game Center</h2>", paragraph("game"),
        heading("purchaseHeading"), paragraph("purchase", apple_link), paragraph("contact", contact_link),
    ))


def build(*, check=False):
    config = json.loads((DIRECTORY / "privacy-english.json").read_text(encoding="utf-8"))
    labels = json.loads((DIRECTORY / "support-labels.json").read_text(encoding="utf-8"))["locales"]
    with (DIRECTORY / "privacy-copy.tsv").open(encoding="utf-8", newline="") as source:
        source_rows = list(DictReader(source, delimiter="\t"))
    rows = {row.pop("locale"): row for row in source_rows}
    if len(labels) != 50 or set(rows) != labels.keys() - ENGLISH or len(rows) != len(source_rows):
        raise ValueError("Puppy Hours requires a privacy policy for each of its 50 listing locales.")
    for locale, row in rows.items():
        if set(row) != set(LOCALE_FIELDS) or any(not text or not text.strip() for text in row.values()):
            raise ValueError(f"Missing privacy policy copy for {locale}")
        for field, term in (("overview", "Daniele Zanni"), ("backup", "iCloud"), ("game", "Game Center"),
                            ("purchase", "StoreKit")):
            if term not in row[field]:
                raise ValueError(f"Missing {term} disclosure for {locale}")
    paths = {DIRECTORY / "privacy.html": page("puppy-hours", config, "en-US", labels, None,
                                                app_path="", entry=True)}
    for locale, label in labels.items():
        body = localized_body(rows[locale], label) if locale in rows else None
        paths[DIRECTORY / locale / "privacy.html"] = page("puppy-hours", config, locale, labels, None,
                                                          body=body, app_path="")
    for path, html in paths.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != html:
                raise ValueError(f"Outdated Puppy Hours privacy page: {path}")
        else:
            path.write_text(html, encoding="utf-8")
    print(f"Verified {len(labels)} Puppy Hours privacy locales and the existing App Store URL.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
