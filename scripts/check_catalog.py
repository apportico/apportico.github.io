"""Check generated HTML, links, assets and preservation of existing support routes."""
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from xml.etree import ElementTree
import json
import re

from build_catalog import APPS as apps, ROOT as root, SITE, STANDALONE_APP_PAGES, STOREFRONTS, llms_document, llms_full_document, route, sitemap_paths
class Check(HTMLParser):
 def __init__(self): super().__init__(); self.links=[];self.ids=[];self.h1=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if tag=='h1':self.h1+=1
  if tag=='img':assert 'alt' in a, a
  for name in ('href','src'):
   if name in a:self.links.append(a[name])
for path in sitemap_paths():
 file=root/path.lstrip('/')/'index.html'
 p=Check();p.feed(file.read_text());assert p.h1==1,(file,p.h1);assert len(p.ids)==len(set(p.ids)),file
 assert '{{' not in file.read_text() and '{arrow}' not in file.read_text()
 for link in p.links:
  u=urlsplit(link)
  if u.scheme or u.netloc: continue
  dest=(root/unquote(u.path).lstrip('/')) if u.path.startswith('/') else (file.parent/unquote(u.path))
  if not u.path:dest=file
  if dest.is_dir():dest/='index.html'
  assert dest.exists(),(file,link)
  if u.fragment and dest.suffix=='.html':
   q=Check();q.feed(dest.read_text());assert u.fragment in q.ids,(dest,u.fragment)
assert len({app['slug'] for app in apps}) == len(apps), 'Duplicate catalog slug'
territories = STOREFRONTS['territories']
for code, name in territories.items():
 assert re.fullmatch(r'[a-z]{2}', code) and name.strip(), (code, name)
picker_apps = set()
for a in apps:
 assert a['store'].startswith('https://apps.apple.com/')
 detail = root/'apps'/a['slug']/'index.html'
 assert detail.exists()
 app_id = a['store'].rsplit('/id', 1)[-1]
 if app_id in STOREFRONTS['apps']:
  picker_apps.add(app_id)
  excluded = STOREFRONTS['apps'][app_id]
  assert len(excluded) == len(set(excluded)) and set(excluded) < set(territories), app_id
  assert a['store'] == f'https://apps.apple.com/app/id{app_id}', app_id
  page = detail.read_text()
  assert f'data-storefront-app="{app_id}"' in page and '/apps/storefront-picker.js' in page, detail
 seen = {a['screenshot']}
 for entry in a.get('gallery', []):
  src = entry['src']
  assert src.startswith('/apps/assets/') and src not in seen and entry['alt'].strip(), (a['slug'], entry)
  asset = (root / src.lstrip('/')).resolve()
  assert asset.is_relative_to(root / 'apps/assets') and asset.is_file(), asset
  seen.add(src)
assert picker_apps == STOREFRONTS['apps'].keys(), 'Storefront choices must belong to a public catalog app'
sitemap=ElementTree.parse(root/'sitemap.xml')
locations=[node.text for node in sitemap.findall('{*}url/{*}loc')]
expected=[SITE+path for path in sitemap_paths()]
assert locations==expected and len(locations)==len(set(locations))
assert 'Sitemap: https://apportico.com/sitemap.xml' in (root/'robots.txt').read_text()
for a in apps:
 path=route(a)
 canonical=SITE+path
 if path in STANDALONE_APP_PAGES:
  assert a['store']==STANDALONE_APP_PAGES[path]
  continue
 page=(root/'apps'/a['slug']/'index.html').read_text()
 assert f'rel="canonical" href="{canonical}"' in page
 schema=json.loads(page.split('<script type="application/ld+json">',1)[1].split('</script>',1)[0])
 assert schema['@type']=='SoftwareApplication' and schema['url']==canonical and schema['installUrl']==a['store']
 assert schema['publisher']['name']==a['publisher']
 assert a['screenshot_device'] in a['devices'] and len(a['use_cases'])==2
 support=a.get('support')
 assert not support or support.startswith('https://') or (support.startswith('/') and not support.startswith('//'))
for path, store in STANDALONE_APP_PAGES.items():
 page=(root/path.lstrip('/')/'index.html').read_text()
 canonical=SITE+path
 assert f'rel="canonical" href="{canonical}"' in page
 assert f'href="{store}"' in page
 schema=json.loads(page.split('<script type="application/ld+json">',1)[1].split('</script>',1)[0])
 assert schema['url']==canonical
assert (root/'CNAME').read_text().strip()=='apportico.com'
assert 'window.location.replace' in (root/'apps/index.html').read_text()
llms=(root/'llms.txt').read_text(encoding='utf-8')
llms_full=(root/'llms-full.txt').read_text(encoding='utf-8')
assert llms==llms_document() and llms.startswith('# Apportico\n') and '\n> ' in llms
assert llms_full==llms_full_document() and llms_full.startswith('# Apportico\n')
for a in apps:
 assert 'retired' not in a or a['retired'] is True, a['slug']
 url=SITE+route(a)
 listed=f'[{a["name"]}]({url})' in llms
 if a.get('retired'):
  assert not listed and url not in llms and f'### {a["name"]}' not in llms_full and url not in llms_full, a['slug']
 else:
  assert listed, a['slug']
  assert a['name'] in llms_full and url in llms_full, a['slug']
print(f'PASS: {len(expected)-1} app routes, local links and assets, canonical URLs, sitemap, structured data, CNAME, legacy redirect, llms.txt and llms-full.txt')
