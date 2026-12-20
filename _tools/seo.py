"""Refresh metadata from the visible service pages. Run with Python 3.9+."""
from pathlib import Path
from html import escape,unescape
import json,re
from xml.etree import ElementTree as ET

root=Path(__file__).resolve().parents[1]
domain='https://чистыйзнак.рф/'.split('/')[2].encode('idna').decode()
base=f'https://{domain}/'
areas=[{'@type':'City','name':'Санкт-Петербург'},{'@type':'AdministrativeArea','name':'Ленинградская область'}]
hours={'@type':'OpeningHoursSpecification','dayOfWeek':['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'],'opens':'08:00','closes':'21:00'}
org={'@type':'Organization','@id':base+'#organization','url':base,'name':'Чистый знак','legalName':'Индивидуальный предприниматель Куранова Виктория Руслановна','taxID':'301726567713','identifier':{'@type':'PropertyValue','propertyID':'ОГРНИП','value':'326300000058718'},'logo':base+'sanitary/brand.png','telephone':'+78129201360','areaServed':areas,'contactPoint':{'@type':'ContactPoint','contactType':'Приём заявок','availableLanguage':'ru','telephone':'+78129201360','hoursAvailable':hours}}
provider={'@id':org['@id']}
site={'@type':'WebSite','@id':base+'#website','name':'Чистый знак','url':base,'inLanguage':'ru-RU','publisher':provider}
# Short headings and descriptions target different search intents.
data={
'index':('Дезинфекция и дезинсекция','Уничтожение насекомых и грызунов, удаление плесени и запахов.'),
'tarakany':('Уничтожение тараканов','Обработка квартир, домов и кафе от тараканов.'),
'klopy':('Уничтожение клопов','Обработка кроватей, диванов и комнат от постельных клопов.'),
'gryzuny':('Дератизация — уничтожение крыс и мышей','Борьба с грызунами в квартирах, подвалах, домах и на складах.'),
'dezinfekciya':('Дезинфекция квартир и офисов','Обработка помещений после болезни и профилактическая дезинфекция.'),
'dezinsekciya':('Дезинсекция — уничтожение насекомых','Обработка от блох, муравьёв, тараканов и клопов. Вид насекомых определит мастер.'),
'plesen':('Удаление плесени и грибка','Обработка стен, потолков и откосов. Ремонт оплачивается отдельно.'),
'zapahi':('Удаление запахов в квартире','Устраняем запахи табака, сырости и домашних животных.'),
'klining':('Уборка после дезинфекции и дезинсекции','Клининг квартиры с учётом сроков и ограничений после обработки.'),
'posle-potopa':('Дезинфекция после затопления','Обработка помещений после протечки. Осушение и ремонт в стоимость не входят.'),
'proizvodstvo':('Дезинфекция цехов и складов','Дезинфекция производственных помещений по графику смен.'),
'audit':('Санитарный аудит помещений','Проверка на следы вредителей и плесени с письменным отчётом.'),
'biznes':('Санитарное обслуживание организаций','Договор на обслуживание кафе, офисов и складов. График и смета для каждого адреса.')}
def plain(text):
 return ' '.join(unescape(re.sub('<[^>]*>',' ',text)).split())
def ref(slug):
 return base+('' if slug=='index' else slug+'.html')
def offers(page):
 rows=re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>',page)
 result=[]
 for label,price in rows:
  nums=re.findall(r'\d+',re.sub(r'\s','',price))
  if not nums:continue
  spec={'@type':'PriceSpecification','priceCurrency':'RUB','minPrice':int(nums[0])}
  if len(nums)>1:spec['maxPrice']=int(nums[1])
  result.append({'@type':'Offer','name':plain(label),'description':'Ориентировочная стоимость. Итог согласуем до начала работ.','priceSpecification':spec})
 return result
sitemap=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
for slug in ['index']+sorted(set(data)-{'index'}):
 keyword,summary=data[slug]
 file=root/(slug+'.html')
 page=file.read_text()
 url=ref(slug)
 home=slug=='index'
 img=base+'sanitary/'+('preview.jpg' if home else slug+'.webp')
 title=keyword+' в Санкт-Петербурге и Ленобласти | Чистый знак'
 if len(title)>76:title=keyword+' в СПб и Ленобласти | Чистый знак'
 rates=offers(page)
 cost='' if home or slug=='biznes' else ' От '+f"{rates[0]['priceSpecification']['minPrice']:,}".replace(',',' ')+' ₽.'
 desc=summary+cost+' Санкт-Петербург и вся Ленинградская область. Заявки ежедневно с 08:00 до 21:00.'
 entity={'@type':'WebPage','@id':url+'#page','url':url,'name':title,'description':desc,'inLanguage':'ru-RU','isPartOf':{'@id':site['@id']},'image':img}
 graph=[org,site,entity]
 if home:
  entity['mainEntity']=provider
  graph.append({'@type':'ItemList','name':'Услуги службы «Чистый знак»','itemListElement':[{'@type':'ListItem','position':n,'name':data[k][0],'url':ref(k)} for n,k in enumerate(re.findall(r'class="tile"[^>]*href="([a-z-]+).html"',page),1)]})
 else:
  service={'@type':'Service','@id':url+'#service','name':keyword,'url':url,'image':img,'serviceType':keyword,'description':summary,'areaServed':areas,'provider':provider}
  if slug!='biznes':service['offers']=rates
  entity['mainEntity']={'@id':service['@id']}
  crumbs={'@type':'BreadcrumbList','@id':url+'#breadcrumbs','itemListElement':[{'@type':'ListItem','position':1,'item':base,'name':'Чистый знак'},{'@type':'ListItem','position':2,'name':keyword,'item':url}]}
  entity['breadcrumb']={'@id':crumbs['@id']}
  graph.extend([service,crumbs])
 questions=re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>',page.split('id="faq">')[1].split('</section>')[0],re.S)
 # Keep repeated general questions marked up only on the homepage.
 if not home:
  questions=[qa for qa in questions if qa[0] not in common_questions]
 else:
  common_questions={q for q,_ in questions}
 graph.append({'@type':'FAQPage','@id':url+'#faq','isPartOf':{'@id':entity['@id']},'mainEntity':[{'@type':'Question','name':plain(q),'acceptedAnswer':{'@type':'Answer','text':plain(a)}} for q,a in questions]})
 head=f'''<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{url}">
'''
 page=re.sub('<title>.*?(?=<meta name="robots")',head,page,flags=re.S)
 tags={'og:type':'website','og:site_name':'Чистый знак','og:locale':'ru_RU','og:title':title,'og:description':desc,'og:url':url,'og:image':img,'og:image:alt':keyword,'twitter:card':'summary_large_image','twitter:title':title,'twitter:description':desc,'twitter:image':img}
 social=''.join('<meta '+('name' if key.startswith('twitter') else 'property')+f'="{key}" content="{escape(val)}">\n' for key,val in tags.items())
 linked=json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
 head=f'<script type="application/ld+json">{linked}</script>\n<script defer src="sanitary/site.js"></script>\n'+social
 page=page[:page.index('<script type="application/ld+json">')]+head+page[page.index('</head>'):]
 file.write_text(page)
 ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=url
from regions import render
render(root, base, org, site, data, sitemap, ET)
ET.indent(sitemap)
ET.ElementTree(sitemap).write(root/'sitemap.xml',encoding='utf-8',xml_declaration=True)
(root/'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n')

# Insert once after all page templates have been rendered.
script, pixel = (root/'_tools/metrika.html').read_text().strip().split('<noscript>')
pixel = '<noscript>' + pixel
for file in (p for p in root.glob('*.html') if not p.match('yandex_*.html')):
 page = file.read_text()
 page = re.sub(r'<!-- Yandex[.]Metrika counter -->.*?<!-- /Yandex[.]Metrika counter -->\n?', '', page, flags=re.S)
 page = re.sub(r'<noscript><div><img src="https://mc[.]yandex[.]ru/watch/.*?</noscript>', '', page, flags=re.S)
 marker = '<meta charset="utf-8">'
 page = page.replace(marker, marker+script, 1).replace('</body>', pixel+'</body>', 1)
 file.write_text(page)
