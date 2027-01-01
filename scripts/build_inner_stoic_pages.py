"""Builds the Inner Stoic support and privacy pages from four-turnings/copy.json. --check only compares."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'four-turnings'
COPY=json.loads((ROOT/'copy.json').read_text('utf-8')); PAGES={}
EN={k:v for k,v in COPY['en-US'].items() if k!='lang'}; assert len(COPY)==50
MAIL='<a href="mailto:daniele@duck.com?subject=Inner%20Stoic%20support"><bdi>daniele@duck.com</bdi></a>'
def page(lang,title,body,css):
    d='rtl' if lang in('ar','he','ur') else 'ltr'
    return f'''<!doctype html>
<html lang="{lang}" dir="{d}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <link rel="stylesheet" href="{css}">
  <title>Inner Stoic · {title}</title>
</head>
<body>
<main>
  <p class="brand">Inner Stoic</p>
  <h1>{title}</h1>
{body}
</main>
</body>
</html>
'''
tags=lambda s:re.findall(r'<[^>]+>',s)
def both(folder,lang,t,css):
    for k in EN: assert t.get(k) and tags(t[k])==tags(EN[k]) and '&' not in t[k],(lang,k)
    p=lambda k:f'  <p>{t[k]}</p>'
    sup='  <ol>\n'+'\n'.join(f"    <li>{t[f'web.s{n}']}</li>" for n in range(1,7))+f"\n  </ol>\n{p('web.s7')}\n  <p>{MAIL}</p>\n  <p><a href=\"privacy.html\">{t['web.privacy.title']}</a></p>"
    pri='\n'.join(p(f'web.p{n}') for n in range(1,6))+f"\n  <p><a href=\"https://www.apple.com/legal/privacy/\">Apple</a> · <a href=\"https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement\">GitHub Pages</a></p>\n  <p>{MAIL}</p>\n  <p><a href=\"support.html\">{t['web.support.title']}</a></p>"
    PAGES[folder+'support.html']=(page(lang,t['web.support.title'],sup,css))
    PAGES[folder+'privacy.html']=(page(lang,t['web.privacy.title'],pri,css))
both('','en',EN,'style.css')
for l,t in COPY.items(): both(l+'/',t['lang'],t,'../style.css')
off=[p for p,s in PAGES.items() if not (ROOT/p).exists() or (ROOT/p).read_text('utf-8')!=s]
if '--check' in sys.argv: sys.exit(f'different: {off}' if off else print(len(PAGES),'pages match'))
for p in off: (ROOT/p).parent.mkdir(exist_ok=True); (ROOT/p).write_text(PAGES[p],'utf-8')
print('written',len(off),'of',len(PAGES))
