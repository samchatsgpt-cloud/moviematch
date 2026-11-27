import json, urllib.request, urllib.parse, time, pathlib
# CC0 structured facts; no third-party posters or descriptions copied.
rows={}
for year in range(1950,2027):
 q='''SELECT ?film ?filmLabel ?imdb ?runtime (GROUP_CONCAT(DISTINCT ?genreLabel;separator=",") AS ?genres) WHERE { ?film wdt:P31 wd:Q11424; wdt:P345 ?imdb; wdt:P577 ?date; wdt:P2047 ?runtime; wdt:P136 ?genre. FILTER(?date >= "%d-01-01T00:00:00Z"^^xsd:dateTime && ?date < "%d-01-01T00:00:00Z"^^xsd:dateTime) ?film rdfs:label ?filmLabel. FILTER(LANG(?filmLabel)="en") ?genre rdfs:label ?genreLabel. FILTER(LANG(?genreLabel)="en") } GROUP BY ?film ?filmLabel ?imdb ?runtime LIMIT 2500'''%(year,year+1)
 url='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':q,'format':'json'})
 for attempt in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'MovieMatchCatalog/1.0 (public open-data catalog builder)','Accept':'application/sparql-results+json'})
   with urllib.request.urlopen(req,timeout=90) as r: data=json.load(r)
   break
  except Exception as e:
   print(year,e,flush=True); time.sleep(5*(attempt+1))
 else: continue
 for b in data['results']['bindings']:
  v=lambda k:b[k]['value']; id=v('imdb')
  if id in rows: continue
  try: runtime=round(float(v('runtime')))
  except ValueError: continue
  if not 40<=runtime<=500: continue
  gs=v('genres').lower(); mapping={'Action':'action','Adventure':'adventure','Animation':'animat','Comedy':'comedy','Crime':'crime','Drama':'drama','Family':'family','Horror':'horror','Mystery':'mystery','Romance':'romance','Sci-Fi':'science fiction','Thriller':'thriller','Music':'music','Sport':'sport','Documentary':'documentary','Western':'western','Fantasy':'fantasy'}
  genres=','.join(k for k,t in mapping.items() if t in gs)
  if not genres: continue
  rows[id]=[v('filmLabel'),year,genres,runtime,None,'','Description unavailable',id,'','Unknown']
 print(year,len(rows),flush=True); time.sleep(1)
if len(rows)<100: raise SystemExit('Too few rows; existing catalog preserved')
pathlib.Path('catalog.json').write_text(json.dumps(list(rows.values()),ensure_ascii=False,separators=(',',':')))
