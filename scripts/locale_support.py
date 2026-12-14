from html import escape
from urllib.parse import quote


RTL = {"ar-SA", "he", "ur-PK"}


def path_for(locale):
    return f"{locale}/support.html"


def tag_for(locale):
    return "nb" if locale == "no" else locale


def support_heading(title, app_name, label, direction):
    if direction != "rtl":
        return escape(title)
    return f'<bdi dir="auto">{escape(app_name)}</bdi> <span class="support-heading-label">{escape(label)}</span>'


def support_page(locale, labels, app_name, public_url, sections, contact, *,
                 default_path="support.html", privacy_path="privacy.html", privacy_in_english=True,
                 app_path=None, footer_links=(), copyright_text="", fallback=False, entry_path=None, language_family=None):
    row = labels[locale]
    lang = tag_for(locale)
    direction = "rtl" if locale in RTL else "ltr"
    title = f'{app_name} · {row["support"]}'
    title_markup = support_heading(title, app_name, row["support"], direction)
    entry_path = default_path if entry_path is None else entry_path
    base = ("../" if "/" in entry_path else "./") if fallback else "../"
    privacy_href = base + privacy_path
    product_link = f'<a href="{escape(base + app_path)}">{escape(app_name)}</a> · ' if app_path else ""
    extra_links = "".join(f' · <a href="{escape(href)}">{escape(label)}</a>' for href, label in footer_links)
    contact_subject = quote(app_name + " support")
    canonical = public_url + (entry_path if fallback else path_for(locale))
    privacy_notice = "" if not privacy_in_english or locale.startswith("en-") else ' <span lang="en" dir="ltr">(English)</span>'
    copyright_notice = f" · <span>{escape(copyright_text)}</span>" if copyright_text else ""
    language_attribute = f' data-support-family="{escape(language_family)}"' if language_family else ""
    links, alternates = [], []
    for code, text in sorted(labels.items()):
        current = ' aria-current="page"' if code == locale and not fallback else ""
        links.append(f'<li><a href="{base}{path_for(code)}" data-locale="{code}" lang="{tag_for(code)}" '
                     f'dir="auto"{current}>{escape(text["languageName"])}</a></li>')
        alternates.append(f'<link rel="alternate" hreflang="{tag_for(code)}" href="{public_url}{path_for(code)}">')
    browser_language = '  <script src="/apps/support-language.js" defer></script>\n' if fallback else ""
    content = []
    for heading, paragraphs in sections:
        text = "".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraphs)
        content.append(f"<section><h2>{escape(heading)}</h2>{text}</section>")
    return f"""<!doctype html>
<html lang="{lang}" dir="{direction}"{language_attribute}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{public_url}{default_path}">
  {"\n  ".join(alternates)}
  <link rel="stylesheet" href="/spin-sprout/support.css">
{browser_language}</head>
<body>
<main>
<h1>{title_markup}</h1>
<details class="support-languages">
  <summary>{escape(row["language"])} · <span dir="auto">{escape(row["languageName"])}</span></summary>
  <nav aria-label="{escape(row["language"])}"><ul>{"\n".join(links)}</ul></nav>
</details>
{"\n".join(content)}
<section>
  <h2>{escape(row["contact"])}</h2>
  <p>{escape(contact)}</p>
  <p><a href="mailto:daniele@duck.com?subject={contact_subject}" dir="ltr">daniele@duck.com</a></p>
</section>
</main>
<footer>{product_link}<a href="{privacy_href}">{escape(row["privacy"])}{privacy_notice}</a>{extra_links}{copyright_notice}</footer>
</body>
</html>
"""
