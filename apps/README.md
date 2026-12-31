# Apportico app collection

Public one-page app showcase: https://apportico.com/

The showcase is now the root `index.html`, with styles and assets retained in this folder. `/apps/` redirects to the root homepage. App support/privacy pages are unchanged.

## Assets and listings

- `assets/apportico-logo.png`: unmodified official Apportico GitHub organization avatar, retrieved from https://avatars.githubusercontent.com/u/142166324?v=4 on 8 November 2026.
- App icons and screenshots: official Apple App Store listing assets for Whenlet (6831935705), Dimensions Planner (6831661912), and Spin Sprout (6831902087).
- Live listing links checked on 8 November 2026. Availability and pricing vary by storefront.

To preview, serve the repository with a local static web server and visit `/`. Before updating, check each App Store listing, validate asset paths, and test desktop and phone layouts. Do not add unreleased products or private release information.

- Added on 9 November 2026: Daycue (6832012323) and Pivotile (6832112459). Icons and screenshots are official Apple listing assets. Listings verified through Apple’s public lookup API in the US and UAE. Descriptions summarize those public listings.

As of 9 November 2026, the homepage is a compact gallery. Dedicated marketing pages now live at `/apps/whenlet/`, `/apps/dimensions-planner/`, `/apps/spin-sprout/`, `/apps/daycue/`, and `/apps/pivotile/`. `/apps/` itself still redirects to the homepage. Marketing content is sourced from the existing verified collection; no new product claims or listings were added.

## Tumblepatch — 10 November 2026

Verified public listing: https://apps.apple.com/us/app/tumblepatch/id6832247736
Official icon and first iPhone screenshot sourced from Apple Lookup API (US storefront, app 6832247736). Screenshot downloaded at 600 × 900 bounding size. Public description confirms offline puzzles, no ads or subscriptions, and a free sample with a one-time unlock.

## Catalog refresh — 16 November 2026

Added Whisper Live (6833964231), Motoring Shelf
(6832641002), and Night Signal (6834916645).
US App Store listings, icons, and first iPhone screenshots were verified
through Apple's public listings and lookup metadata. Marketing copy describes
public app features; see the App Store for current offers and availability.

## Showcase galleries

The catalog includes Drawbright and adds screenshot galleries to 17 app pages.
The iPhone galleries and Candle Gremlins Apple TV gallery use official US
App Store artwork. Counterlift and The Quiet Wild retain the Apple TV artwork
from the showcase update. The Drawbright and Whisper Live marketing URLs
forward to their catalog pages and retain direct support and privacy links.

Use the app ID in each filename with the Apple catalog lookup endpoint,
`https://itunes.apple.com/lookup?id=APP_ID&country=us&entity=software`.
The response provides artwork under `artworkUrl512` and device screenshots
under `screenshotUrls` and `appletvScreenshotUrls` where available.

## Released portfolio · 13 December 2026

Added Flag Detective, Every Cat, Field Atlas, and Puppy Hours from their live U.S. App Store
listings. Each page uses the official 512-pixel icon and the first three iPhone
screenshots from Apple’s public Lookup API. Device labels reflect the verified
public platforms. The homepage also links to the existing Basketball Streaks
page, which the generator preserves.

## Released portfolio · 31 December 2026

Added Job Offer Calculator, Dinosaur Field Notes, Horde Survival: Lanternfall,
and Bottle: Spin the Bottle from their live U.S. App Store listings. Each page
uses the official 512-pixel icon and the first three iPhone screenshots from
Apple’s public Lookup API. Dinosaur Field Notes support and privacy stay at the
existing `/fossil-field-notes/` addresses. Job Offer Calculator includes a
gross-pay comparison tool on its catalog page.
