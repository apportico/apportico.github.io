from csv import DictReader
from html import escape
import json
from pathlib import Path
from string import Formatter
import sys

from build_game_privacy import page


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "apps"
APPLE = "https://www.apple.com/legal/privacy/"
GAME_CENTER = "https://www.apple.com/legal/privacy/data/en/game-center/"
FIELDS = {"last-fare": "last_data", "snowball-yard": "snow_data",
          "ink-and-block": "ink_data", "quiet-wild": "wild_data"}
PLACEHOLDERS = {"store": {"app", "data"}, "access": {"content"}, "snow_access": {"full"}}


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as file:
        source = list(DictReader(file, delimiter="\t"))
    rows = {row.pop("locale"): row for row in source}
    if len(rows) != len(source) or any(not all(row.values()) for row in rows.values()):
        raise ValueError(f"Duplicate or missing copy in {path.name}")
    return rows


def translated(slug, config, values, labels, contact):
    for key, text in values.items():
        actual = {field for _, field, _, _ in Formatter().parse(text) if field is not None}
        if actual != PLACEHOLDERS.get(key, set()):
            raise ValueError(f"Unexpected placeholder in {slug}: {key}")
    text = escape(values["store"].format(app=config["app"], data=values[FIELDS[slug]]))
    account = values["wild_account"] if slug == "quiet-wild" else values["common_account"]
    local = f"{text} {escape(account)}"
    policy_label = escape(labels["privacy"])
    apple = f' <a href="{APPLE}" hreflang="en">Apple · {policy_label}</a>'
    game_center = f' <a href="{GAME_CENTER}" hreflang="en">Game Center · {policy_label}</a>'
    restored = escape(values["payment"])
    if slug == "last-fare":
        local += " " + escape(values["last_no_data"])
        paragraphs = [local, escape(values["fiction"]),
                      f'{restored} {escape(values["access"].format(content=values["case"]))}{apple}']
    elif slug == "snowball-yard":
        paragraphs = [local, f'{restored} {escape(values["snow_access"].format(full=labels["full"]))}',
                      f'{escape(values["player_id"])} {escape(values["snow_center"])}{apple}']
    elif slug == "ink-and-block":
        paragraphs = [local, f'{restored} {escape(values["access"].format(content=labels["full"]))}',
                      f'{escape(values["player_id"])}{apple}']
    else:
        paragraphs = [local, f'{escape(values["wild_center"])}{game_center}',
                      f'{restored} {escape(values["wild_access"])}{apple}']
    paragraphs.append(escape(contact))
    return "\n".join(f"<p>{paragraph}</p>" for paragraph in paragraphs)


def build(*, check=False):
    originals = json.loads((ASSETS / "story-puzzle-privacy-english.json").read_text(encoding="utf-8"))
    copy = read_tsv(ASSETS / "story-puzzle-policy-copy.tsv")
    contacts = read_tsv(ASSETS / "game-privacy-copy.tsv")
    for slug, config in originals.items():
        directory = ROOT / slug
        labels = json.loads((directory / "support-labels.json").read_text(encoding="utf-8"))["locales"]
        if len(labels) != 50 or copy.keys() != {locale for locale in labels if not locale.startswith("en-")}:
            raise ValueError(f"Policy locales do not match support for {slug}")
        existing = config["entryPath"]
        app_path = f"/{slug}/en/index.html" if slug == "snowball-yard" else ""
        files = {directory / existing: page(slug, config, "en-US", labels, None, entry=True,
                                            default_policy_path=existing, app_path=app_path)}
        for locale, label in labels.items():
            body = translated(slug, config, copy[locale], label, contacts[locale]["support"]) if locale in copy else None
            files[directory / locale / "privacy.html"] = page(slug, config, locale, labels, None, body=body,
                                                             default_policy_path=existing, app_path=app_path)
        for path, html in files.items():
            if check:
                if not path.is_file() or path.read_text(encoding="utf-8") != html:
                    raise ValueError(f"Outdated policy: {path.relative_to(ROOT)}")
            else:
                path.parent.mkdir(exist_ok=True)
                path.write_text(html, encoding="utf-8")
        print(f"Verified {len(labels)} localized policies and the existing App Store URL for {slug}.")


if __name__ == "__main__":
    build(check="--check" in sys.argv[1:])
