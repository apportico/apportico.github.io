# Apportico app collection

Public app showcase: https://apportico.com/

Static HTML and CSS, no build step required. The root `index.html` is the showcase, using `apps/style.css` and `apps/assets/`. The legacy `/apps/` address redirects to the homepage. Existing app support and privacy pages stay at their original paths.

## Local development

Run `python -m http.server 8000` from the repository root, then open http://localhost:8000/. Validate the root page, legacy redirect, asset paths, App Store links, and phone/desktop layouts after edits.

## Assets and listings

See [apps/README.md](apps/README.md) for asset provenance. Add only verified public App Store listings; do not publish private release information.

## Hosting

GitHub Pages serves this repository. The `CNAME` file contains `apportico.com`; configure the matching domain in repository Settings → Pages. Keep DNS ownership verification in place and enable Enforce HTTPS once the certificate is available.

## App gallery and detail pages

The homepage has compact cards with separate detail and App Store links. Each verified app has a page at `/apps/<slug>/`. Existing root-level support and privacy routes are deliberately preserved.

To add or update an app, edit `apps/catalog.json` using verified public listing information and add its official assets in `apps/assets/`. The shared home layout is `apps/home-template.html` and the detail layout is in `scripts/build_catalog.py`.

Storefront choices on verified portfolio pages come from `apps/storefronts.json`. Refresh the checked date, territory names and excluded countries when an updated portfolio audit verifies public listings. The direct links open Apple’s regional product pages. Customers still download through their Apple Account region.

For a hand-authored app page, register its canonical path and App Store link in `STANDALONE_APP_PAGES` in `scripts/build_catalog.py`. The sitemap generator and catalog checker both use that list.

Run `python scripts/build_catalog.py` then `python scripts/check_catalog.py`. Commit the catalog, generated `index.html`, generated app detail pages, `llms.txt`, and `llms-full.txt` together. Serving is still buildless: no runtime JavaScript or framework needed. Test desktop and narrow phone widths before publication.

`llms.txt` and `llms-full.txt` are generated from `apps/catalog.json` and published at the site root. `llms.txt` lists every catalog app by category with a link to `/apps/<slug>/`. `llms-full.txt` includes the catalog details for each app. GitHub Pages serves both files as plain text.

Flag Detective support uses `flag-detective/support-copy.tsv` and the app labels recorded in `flag-detective/support-labels.json`. Run `python scripts/build_flag_detective_support.py` after editing either file and commit the regenerated pages. `python scripts/build_flag_detective_support.py --check` verifies the fallback and all 50 locale pages.

Spin Sprout support and privacy use `spin-sprout/support-copy.json` and `spin-sprout/privacy-copy.tsv`. Run `python scripts/build_spin_sprout_support.py` after editing either source. Run it with `--check` to verify the 50 support and privacy routes and the original support URL.

Stampbound (Field Atlas until version 1.4) keeps its `field-atlas/` addresses. Its support and privacy texts are in `field-atlas/page-copy.json` and the app’s button names in `field-atlas/support-labels.json`. After editing them, run `python scripts/build_field_atlas_support.py` and `python scripts/build_field_and_cat_privacy.py` and commit the generated pages. The `--check` option verifies all 50 locale pages and the existing support and privacy URLs.

Snowball Yard support uses `snowball-yard/support-copy.tsv` and labels verified against the shipped iOS and Apple TV versions in `snowball-yard/support-labels.json`. Run `python scripts/build_snowball_yard_support.py` after changing either file. Run it with `--check` to verify the original URL and all 50 locale pages.

The Quiet Wild support uses `quiet-wild/support-copy.tsv` and labels verified against its signed iOS and Apple TV versions in `quiet-wild/support-labels.json`. Run `python scripts/build_quiet_wild_support.py` after changing either file. The `--check` option verifies the original Support URL and all 50 locale pages.

The Great Cheese Heist support uses `the-great-cheese-heist/support-copy.tsv` and labels from the signed iOS and Apple TV builds in `the-great-cheese-heist/support-labels.json`. Run `python scripts/build_cheese_heist_support.py` after editing either source. The `--check` option verifies the original Support URL and all 50 locale pages.

FIRE Horizon support and privacy use `fire-horizon/copy.json` with the English pages as the layout. Run `python scripts/build_fire_horizon_pages.py` after editing either, and with `--check` to verify the 46 translated languages. The app links to these folders by its own language codes.

Stonebody support and privacy use `stonebody/copy.json` in the same way. Run `python scripts/build_stonebody_pages.py`, with `--check` to verify. Button names in bold must match the app’s own translations.

Puppy Hours support uses `puppy-hours/support-copy.tsv` and labels checked against the signed iOS and Mac builds in `puppy-hours/support-labels.json`. Run `python scripts/build_puppy_hours_support.py` after changing either source. The `--check` option verifies the current link and all 50 locale pages.

Candle Gremlins support uses `candle-gremlins/support-copy.tsv` and the verified Apple TV labels in `candle-gremlins/support-labels.json`. Run `python scripts/build_candle_gremlins_support.py` after changing either source. The `--check` option also verifies the legacy Pocket Poltergeist support redirect.

Night Garden support and privacy use `night-garden/support-copy.tsv`, `night-garden/support-labels.json` and `night-garden/privacy-copy.tsv`. Run `python scripts/build_night_garden_support.py` to regenerate the 50 pairs. Run it with `--check` to verify the original support and privacy URLs and all localized pages.

Last Fare support uses `last-fare/support-copy.tsv` and the verified English game-language disclosures in `last-fare/support-labels.json`. Run `python scripts/build_last_fare_support.py` after either source changes. Run it with `--check` to verify the 50 locale pages and the existing support URL.

Woodland support and privacy use `woodland/help-copy.tsv` and the build 4 strings in `woodland/help-labels.json`. Run `python scripts/build_woodland_help.py` to regenerate all 50 locale pairs. `--check` verifies them and the original support and privacy URLs.

Basketball Streaks support and privacy pages use `basketball-streaks/support-copy.tsv`, `support-labels.json` and `privacy-copy.tsv`. Run `python scripts/build_basketball_streaks_privacy.py` and `python scripts/build_basketball_streaks_support.py` to regenerate the pages. Use `--check` with both scripts to verify all 50 locales and the existing App Store URLs.

Tight Spot, Candle Gremlins, and The Great Cheese Heist privacy pages use `apps/game-privacy-copy.tsv` and the existing English policy text in `apps/game-privacy-settings.json`. Run `python scripts/build_game_privacy.py` after editing either source, and use `--check` to verify all locales and their existing App Store addresses, including the Pocket Poltergeist alias. Regenerate the matching support pages with each game's support builder after editing support labels.

Run `python scripts/build_additional_privacy.py` to regenerate the privacy pages for Flag Detective. The English source policy is in `apps/additional-privacy-originals.json`. Use `--check` to verify generated files.

Run `python scripts/build_story_puzzle_privacy.py` to regenerate the privacy pages for Last Fare, Snowball Yard, and The Quiet Wild. The source files are `apps/story-puzzle-policy-copy.tsv` and `apps/story-puzzle-privacy-english.json`. Use `--check` to verify all 50 locales and the link already saved with Apple for each app.

Run `python scripts/build_puppy_hours_privacy.py` after editing the translation table `puppy-hours/privacy-copy.tsv` or the original English copy in `puppy-hours/privacy-english.json`. Use `--check` to verify all 50 policy locales and the URL already saved in App Store Connect.

Run `python scripts/build_field_and_cat_privacy.py` to regenerate the Stampbound and Every Cat privacy pages. Every Cat uses `apps/field-cat-policy-originals.json` and `apps/field-cat-policy-copy.tsv`. Use `--check` to verify all 50 locales for both apps and Every Cat’s original Spanish URL.

Horse Coloring Book support and privacy pages use `horse-coloring/copy.json`, taken from the app. Run `python scripts/build_horse_coloring_pages.py --import <path to Localizable.xcstrings>` to refresh it, then run the script without options. Use `--check` to verify all 50 locale pairs.

Bird Coloring Book support and privacy pages use `bird-coloring/copy.json`, taken from the app repository. Run `python scripts/build_bird_coloring_pages.py --import <path to Release/web-texts-translated.json>` to refresh it, then run the script without options. Use `--check` to verify all 50 locale pairs.

Inner Stoic support and privacy pages use `four-turnings/copy.json`, taken from the reviewed translations in the app repository. Run `python scripts/build_inner_stoic_pages.py` after editing it. Use `--check` to verify all 50 locale pairs.

Dinosaur Coloring by Number support and privacy pages use `dinosaur-coloring/copy.json`, taken from the app repository. Run `python scripts/build_dinosaur_coloring_pages.py --import <path to Release/web-texts-translated.json>` to refresh it, then run the script without options. Use `--check` to verify all 50 locale pairs.
