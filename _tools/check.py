"""Offline checks for local links, structured data, and sitemap consistency."""
from pathlib import Path
from regions import cities,guides,districts
from urllib.parse import urlsplit
import json,re
from html import unescape
from xml.etree import ElementTree as ET

root=Path(__file__).resolve().parents[1]
base='https://xn--80ancehqzi6b4b.xn--p1ai/'
pages=sorted((p for p in root.glob('*.html') if not p.match('yandex_*.html')))
urls=set()
titles=set()
descriptions=set()
for page in pages:
 html=page.read_text()
 assert html.count('https://mc.yandex.ru/metrika/tag.js?id=115233025')==1,page
 assert html.count("115233025,'init'")==1,page
 assert html.count('https://mc.yandex.ru/watch/115233025')==1,page
 assert html.count('<h1')==1 and not re.search('noindex|qasite[.]ru|@schema',html),page
 link=base+('' if page.name=='index.html' else page.name)
 assert f'rel="canonical" href="{link}"' in html and f'property="og:url" content="{link}"' in html,page
 graph=json.loads(re.search('<script type="application/ld[+]json">(.*?)</script>',html,re.S)[1])['@graph']
 nodes={n['@type']:n for n in graph}
 assert nodes['WebPage']['url']==link and nodes['FAQPage']['mainEntity'],page
 faq=html.split('id="faq">',1)[1].split('</section>',1)[0]
 def clean(value):
  return ' '.join(unescape(re.sub('<[^>]*>', ' ', value)).split())
 pairs=[(clean(q),clean(a)) for q,a in re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>',faq,re.S)]
 assert len(dict(pairs))==len(pairs)==faq.count('<details'),page
 marked=[(item['name'],item['acceptedAnswer']['text']) for item in nodes['FAQPage']['mainEntity']]
 assert all(pair in pairs for pair in marked),page
 if page.name=='index.html':
  assert marked==pairs,page
 assert '08:00' in html.split('</head>')[1] and '21:00' in html.split('</head>')[1],page
 if page.name=='index.html':
  assert len(nodes['ItemList']['itemListElement'])==len(pages)-1-len(cities)-len(guides)-len(districts)
 else:
  assert nodes['Article' if page.stem in guides else 'Service']['url']==link and nodes['BreadcrumbList']['itemListElement'][-1]['item']==link
 if page.stem in districts:
  area=nodes['Service']['areaServed']
  assert area['name']==districts[page.stem][0]+' район' and area['containedInPlace']['name']=='Санкт-Петербург'
  assert f'href="{page.name}"' in (root/'index.html').read_text()
 urls.add(link)
 titles.add(nodes['WebPage']['name'])
 descriptions.add(nodes['WebPage']['description'])
 for value in re.findall(r'(?:srcset|href|src)="([^"]+)"',html):
  u=urlsplit(value)
  if u.scheme:continue
  target=(root/('index.html' if u.path=='./' else u.path)) if u.path else page
  assert target.is_file() and (not u.fragment or f'id="{u.fragment}"' in target.read_text()),(page,value)
assert len(urls)==len(titles)==len(descriptions)==len(pages)
assert urls=={loc.text for loc in ET.parse(root/'sitemap.xml').findall('.//{*}loc')}
assert base+'sitemap.xml' in (root/'robots.txt').read_text()
print(len(pages),'pages OK')
