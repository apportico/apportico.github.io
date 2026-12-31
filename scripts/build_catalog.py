"""Generate the public app catalog and canonical discovery files."""

from html import escape
import json
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parent.parent
SITE = "https://apportico.com"
APPS = json.loads((ROOT / "apps/catalog.json").read_text())
STOREFRONTS = json.loads((ROOT / "apps/storefronts.json").read_text())
STANDALONE_APP_PAGES = {
    "/apps/basketball-streaks/": "https://apps.apple.com/app/id6838932033",
}
ARROW = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 19 19 5M5 5h14v14"/></svg>'
HEADER = '''<header class="wrap"><a class="brand" href="/" aria-label="Apportico home"><img class="official-logo" src="/apps/assets/apportico-logo.png" alt="" width="56" height="56">apportico</a><nav aria-label="Main navigation"><a href="/#about">The studio</a><a href="/#apps" class="nav-pill">All apps <span aria-hidden="true">→</span></a></nav></header>'''
FOOTER = '''<footer class="wrap"><a href="/" class="brand"><img class="official-logo" src="/apps/assets/apportico-logo.png" alt="" width="44" height="44">apportico</a><span>Small apps. More possibility.</span><a href="/#apps">Back to the collection ↑</a></footer>'''


def route(app):
    return f'/apps/{app["slug"]}/'


def sitemap_paths():
    return list(dict.fromkeys(("/", *(route(app) for app in APPS), *STANDALONE_APP_PAGES)))


def info_href(app, key):
    default = f'/{app["slug"]}/{key}.html'
    return app.get(key) or (default if (ROOT / default.lstrip("/")).is_file() else None)


def absolute_href(href):
    return SITE + href if href.startswith("/") else href


def support_links(app):
    links = []
    for key, label in (("support", "Support"), ("privacy", "Privacy")):
        href = info_href(app, key)
        if href:
            links.append(f'<a href="{escape(href)}">{label}</a>')
    return f'<nav class="support-links" aria-label="App information">{"".join(links)}</nav>' if links else ""


def store_link(app, css_class, label):
    return (
        f'<a class="{css_class}" href="{escape(app["store"])}" target="_blank" rel="noopener" '
        f'aria-label="View {escape(app["name"])} on the App Store (opens in new tab)">{label} {ARROW}</a>'
    )


def storefront_picker(app):
    app_id = app["store"].rsplit("/id", 1)[-1]
    if app_id not in STOREFRONTS["apps"]:
        return ""
    return f'''
      <details class="storefront-picker" data-storefront-app="{app_id}">
      <summary>Choose an App Store country or region</summary>
      <div class="storefront-picker-actions">
        <select aria-label="App Store country or region" disabled><option value="">Select a country or region</option></select>
        <a class="card-store" hidden>Open storefront</a>
      </div>
      <p class="storefront-picker-status" role="status"></p>
    </details><script src="/apps/storefront-picker.js" defer></script>'''


def card(app, index):
    name = escape(app["name"])
    path = route(app)
    platforms = escape(", ".join(app["devices"]))
    return f"""
      <article class="app-card product-{index}" id="{app["slug"]}">
        <a class="card-art" href="{path}" aria-label="Explore {name}">
          <img src="{app["icon"]}" alt="" width="112" height="112" loading="lazy">
          <span class="card-art-label">{escape(app["label"])}</span><span class="card-arrow" aria-hidden="true">{ARROW}</span>
        </a>
        <div class="card-copy"><span class="category">{escape(app["category"])}</span>
          <h3><a href="{path}">{name}</a></h3>
          <p class="card-platforms">{platforms}</p>
          <p>{escape(app["description"])}</p>
          <div class="card-actions"><a class="details-link" href="{path}" aria-label="View {name} details">View details <span aria-hidden="true">→</span></a>
            {store_link(app, "card-store", "App Store")}</div>
        </div>
      </article>"""


def related_links(app):
    return "".join(
        f'<a class="related-app" href="{route(other)}"><img src="{other["icon"]}" alt="" width="44" height="44" loading="lazy"><span>{escape(other["name"])}</span><span aria-hidden="true">{ARROW}</span></a>'
        for other in APPS if other != app
    )


def app_schema(app, canonical):
    schema = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": app["name"],
        "url": canonical,
        "description": app["description"],
        "image": SITE + app["icon"],
        "screenshot": SITE + app["screenshot"],
        "operatingSystem": ", ".join(dict.fromkeys({
            "iPhone": "iOS", "iPad": "iPadOS", "Apple Watch": "watchOS", "Apple TV": "tvOS", "Mac": "macOS",
        }[device] for device in app["devices"])),
        "installUrl": app["store"],
        "publisher": {"@type": "Person", "name": app["publisher"]},
    }
    return json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")


def detail(app, index):
    name = escape(app["name"])
    description = escape(app["description"])
    query = escape(app["seo_title"])
    title = f"{name} | {query} | Apportico"
    canonical = SITE + route(app)
    platforms = escape(", ".join(app["devices"]))
    headline = "<br>".join(map(escape, app["headline"].split("<br>")))
    use_cases = "".join(f"<li>{escape(use)}</li>" for use in app["use_cases"])
    device = escape(app["screenshot_device"])
    screenshot_layout = " detail-visual-tv" if app["screenshot_device"] == "Apple TV" else ""
    gallery = screenshot_gallery(app)
    extras = extra_sections(app)
    tool = SALARY_CALCULATOR if app.get("tool") == "salary-calculator" else ""
    tool_script = SALARY_CALCULATOR_SCRIPT if app.get("tool") == "salary-calculator" else ""
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#101114"><title>{title}</title>
<meta name="description" content="{description}"><link rel="canonical" href="{canonical}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{description}">
<meta property="og:type" content="website"><meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}{app["icon"]}"><meta name="twitter:card" content="summary">
<link rel="icon" href="/apps/assets/apportico-logo.png"><link rel="stylesheet" href="/apps/style.css">
<script type="application/ld+json">{app_schema(app, canonical)}</script>
</head><body><a class="skip" href="#app">Skip to app details</a>{HEADER}
<main id="app" class="app-detail wrap"><a class="back-link" href="/#apps">← All apps</a>
  <section class="detail-hero product-{index}" aria-labelledby="app-name">
    <div class="detail-copy">
      <div class="detail-identity">
        <img src="{app["icon"]}" alt="" width="76" height="76">
        <div><span class="category">{platforms}</span><h1 id="app-name">{name}<span>{query}</span></h1></div>
      </div>
      <p class="detail-headline">{headline}</p><p class="detail-description">{description}</p>
      <ul class="detail-use-cases">{use_cases}</ul>
      {store_link(app, "store", "View on the App Store")}{storefront_picker(app)}
      <span class="publisher">Published by {escape(app["publisher"])}</span>
      <p class="detail-availability">Check the App Store for pricing, device requirements and availability in your country.</p>{support_links(app)}
    </div>
    <div class="detail-visual{screenshot_layout}">
      <span class="visual-label">{device} screenshot</span>
      <a class="screenshot-link" href="{app["screenshot"]}" aria-label="View full-size {name} screenshot">
        <img class="detail-screen" src="{app["screenshot"]}" alt="{name} on {device}" width="600">
      </a><span class="screenshot-caption">Tap to view full size</span>
    </div>
  </section>{tool}{gallery}{extras}
  <section class="more-apps" aria-labelledby="more-heading"><div class="section-top">
    <h2 id="more-heading">Explore more apps</h2><a href="/#apps" class="details-link">All apps →</a>
  </div><div class="related-grid">{related_links(app)}</div></section>
</main>{FOOTER}{tool_script}</body></html>
"""


SALARY_CALCULATOR = '''
  <section class="detail-gallery" aria-labelledby="calc-title"><h2 id="calc-title">Compare two job offers</h2><div class="calc" aria-labelledby="calc-title" role="region">
<p>Use the same currency and gross amounts for both offers.</p>
<div class="offers">
<fieldset><legend>Offer 1</legend>
<label>Salary<input id="s1" type="number" min="0" step="any" value="6000"></label>
<label>Salary period<select id="sp1"><option value="1">Yearly</option><option value="12" selected>Monthly</option><option value="26">Every two weeks</option><option value="52">Weekly</option></select></label>
<label>Recurring bonus per payment<input id="b1" type="number" min="0" step="any" value="6000"></label>
<label>Bonus period<select id="bp1"><option value="1" selected>Yearly</option><option value="12">Monthly</option><option value="26">Every two weeks</option><option value="52">Weekly</option></select></label>
<p class="total" id="t1"></p></fieldset><fieldset><legend>Offer 2</legend>
<label>Salary<input id="s2" type="number" min="0" step="any" value="76000"></label>
<label>Salary period<select id="sp2"><option value="1" selected>Yearly</option><option value="12">Monthly</option><option value="26">Every two weeks</option><option value="52">Weekly</option></select></label>
<label>Recurring bonus per payment<input id="b2" type="number" min="0" step="any" value="0"></label>
<label>Bonus period<select id="bp2"><option value="1" selected>Yearly</option><option value="12">Monthly</option><option value="26">Every two weeks</option><option value="52">Weekly</option></select></label>
<p class="total" id="t2"></p></fieldset></div><p id="difference" role="status" aria-live="polite"></p><p class="small">Gross annual pay only. Taxes, equity, benefits, and one-time bonuses are not included. Nothing you enter is sent or saved.</p></div></section>'''

SALARY_CALCULATOR_SCRIPT = '''<script>
(function(){
 const $=id=>document.getElementById(id);
 const fmt=n=>n.toLocaleString('en-US',{maximumFractionDigits:2});
 function update(){
  const totals=[];
  for(const n of [1,2]){
   const a=$('s'+n).value,b=$('b'+n).value;
   const salary=Number(a),bonus=b===''?0:Number(b);
   if(a===''||!Number.isFinite(salary)||!Number.isFinite(bonus)||salary<0||bonus<0){totals.push(null);$('t'+n).textContent='Enter a salary and amounts of zero or more.';continue;}
   const total=salary*Number($('sp'+n).value)+bonus*Number($('bp'+n).value);
   totals.push(total);$('t'+n).textContent=fmt(total)+' per year';
  }
  if(totals.includes(null)){$('difference').textContent='';return;}
  const d=totals[1]-totals[0];
  $('difference').textContent=Math.abs(d)<0.005?'Both offers pay the same annual gross amount.':`Offer ${d>0?2:1} pays ${fmt(Math.abs(d))} more per year.`;
 }
 document.querySelectorAll('.calc input,.calc select').forEach(e=>e.addEventListener('input',update));
 update();
})();
</script>'''


def extra_sections(app):
    chunks = []
    if app.get("tips"):
        heading = escape(app.get("tips_heading") or "Tips")
        items = "".join(f"<li>{escape(tip)}</li>" for tip in app["tips"])
        chunks.append(
            '\n  <section class="detail-gallery" aria-labelledby="tips-heading">'
            f'<h2 id="tips-heading">{heading}</h2>'
            f'<ul class="detail-use-cases">{items}</ul></section>'
        )
    if app.get("free"):
        heading = escape(app.get("free_heading") or "What's free")
        paras = "".join(f'<p class="detail-description">{escape(paragraph)}</p>' for paragraph in app["free"])
        chunks.append(
            '\n  <section class="detail-gallery" aria-labelledby="free-heading">'
            f'<h2 id="free-heading">{heading}</h2>{paras}</section>'
        )
    return "".join(chunks)


def screenshot_gallery(app):
    images = app.get("gallery", [])
    if not images:
        return ""
    items = []
    for image in images:
        src = escape(image["src"])
        alt = escape(image["alt"])
        items.append(
            f'<li><a href="{src}"><img src="{src}" alt="{alt}" loading="lazy" decoding="async"></a></li>'
        )
    layout = " screenshot-gallery-tv" if app["screenshot_device"] == "Apple TV" else ""
    return (
        '\n  <section class="detail-gallery" aria-labelledby="screenshots-heading">'
        '<h2 id="screenshots-heading">Screenshots</h2>'
        f'<ul class="screenshot-gallery{layout}">{"".join(items)}</ul></section>'
    )


def category_heading(category):
    return " · ".join(part.title() for part in category.split(" · "))


def llms_apps():
    return [app for app in APPS if not app.get("retired")]


def catalog_groups():
    groups = {}
    for app in llms_apps():
        groups.setdefault(app["category"], []).append(app)
    return groups


def catalog_platforms():
    preferred = ("iPhone", "iPad", "Apple Watch", "Mac", "Apple TV")
    present = {device for app in llms_apps() for device in app["devices"]}
    devices = [device for device in preferred if device in present]
    devices.extend(sorted(present.difference(devices)))
    if len(devices) == 1:
        return devices[0]
    if len(devices) == 2:
        return f"{devices[0]} and {devices[1]}"
    return ", ".join(devices[:-1]) + f", and {devices[-1]}"


def llms_summary():
    return (
        f"Apportico publishes {len(llms_apps())} apps for {catalog_platforms()}. "
        "Each entry links to the app page on this site."
    )


def llms_document():
    lines = [
        "# Apportico",
        "",
        f"> {llms_summary()}",
        "",
        f"The complete catalog text for each app is in [llms-full.txt]({SITE}/llms-full.txt).",
        "",
    ]
    for category, apps in catalog_groups().items():
        lines.append(f"## {category_heading(category)}")
        lines.append("")
        for app in apps:
            lines.append(f"- [{app['name']}]({SITE}{route(app)}): {app['description']}")
        lines.append("")
    return "\n".join(lines)


def llms_full_document():
    lines = [
        "# Apportico",
        "",
        f"> {llms_summary()}",
        "",
        "This file includes the catalog details for each app: page URL, App Store link, platforms, description, features, what's free, tips, and support and privacy links.",
        "",
    ]
    for category, apps in catalog_groups().items():
        lines.append(f"## {category_heading(category)}")
        lines.append("")
        for app in apps:
            lines.append(f"### {app['name']}")
            lines.append("")
            lines.append(f"- URL: {SITE}{route(app)}")
            lines.append(f"- App Store: {app['store']}")
            lines.append(f"- Platforms: {', '.join(app['devices'])}")
            lines.append(f"- Description: {app['description']}")
            if app.get("use_cases"):
                lines.append("- Features:")
                for use in app["use_cases"]:
                    lines.append(f"  - {use}")
            if app.get("free"):
                heading = app.get("free_heading") or "What's free"
                lines.append(f"- {heading}:")
                for paragraph in app["free"]:
                    lines.append(f"  - {paragraph}")
            if app.get("tips"):
                heading = app.get("tips_heading") or "Tips"
                lines.append(f"- {heading}:")
                for tip in app["tips"]:
                    lines.append(f"  - {tip}")
            support = info_href(app, "support")
            privacy = info_href(app, "privacy")
            if support:
                lines.append(f"- Support: {absolute_href(support)}")
            if privacy:
                lines.append(f"- Privacy: {absolute_href(privacy)}")
            lines.append("")
    return "\n".join(lines)


def write_discovery_files():
    sitemap = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in sitemap_paths():
        url = ElementTree.SubElement(sitemap, "url")
        ElementTree.SubElement(url, "loc").text = SITE + path
    ElementTree.indent(sitemap)
    ElementTree.ElementTree(sitemap).write(ROOT / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (ROOT / "robots.txt").write_text(f"User-agent: *\nDisallow:\n\nSitemap: {SITE}/sitemap.xml\n")
    (ROOT / "llms.txt").write_text(llms_document(), encoding="utf-8")
    (ROOT / "llms-full.txt").write_text(llms_full_document(), encoding="utf-8")


def main():
    cards = []
    for index, app in enumerate(APPS):
        cards.append(card(app, index))
        if route(app) in STANDALONE_APP_PAGES:
            continue
        destination = ROOT / route(app).strip("/")
        destination.mkdir(exist_ok=True)
        (destination / "index.html").write_text(detail(app, index))
    home = (ROOT / "apps/home-template.html").read_text()
    home = home.replace("{{CATALOG}}", '<div class="app-grid">' + "".join(cards) + "</div>")
    home = home.replace("THE COLLECTION / 01—06", f"THE COLLECTION / {len(APPS):02} APPS")
    (ROOT / "index.html").write_text(home + "\n")
    write_discovery_files()
    print(f"Generated homepage with {len(APPS)} app cards, sitemap with {len(sitemap_paths())-1} app pages, llms.txt and llms-full.txt")


if __name__ == "__main__":
    main()
