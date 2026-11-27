import json, urllib.request, urllib.parse, urllib.error, time, pathlib, re
from email.utils import parsedate_to_datetime

# CC0 structured facts. Preserve the existing catalog across runs.
path = pathlib.Path('catalog.json')
rows = {}
if path.exists():
    for row in json.loads(path.read_text()):
        if isinstance(row, list) and len(row) >= 10:
            rows[row[7]] = row
completed = {row[1] for row in rows.values()}
deadline = time.monotonic() + 45 * 60
next_request = 0

def save():
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(list(rows.values()), ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    tmp.replace(path)

def retry_delay(value):
    try:
        return max(65, float(value))
    except (ValueError, TypeError):
        try:
            return max(65, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 65

for year in range(2026, 1949, -1):
 if year in completed:
  continue
 if time.monotonic() + 100 >= deadline:
  break
 q='''SELECT ?film ?filmLabel ?imdb ?runtime (GROUP_CONCAT(DISTINCT ?genreLabel;separator=",") AS ?genres) WHERE { ?film wdt:P31 wd:Q11424; wdt:P345 ?imdb; wdt:P577 ?date; wdt:P2047 ?runtime; wdt:P136 ?genre. FILTER(?date >= "%d-01-01T00:00:00Z"^^xsd:dateTime && ?date < "%d-01-01T00:00:00Z"^^xsd:dateTime) ?film rdfs:label ?filmLabel. FILTER(LANG(?filmLabel)="en") ?genre rdfs:label ?genreLabel. FILTER(LANG(?genreLabel)="en") } GROUP BY ?film ?filmLabel ?imdb ?runtime LIMIT 2500'''%(year,year+1)
 url='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':q,'format':'json'})
 data = None
 for attempt in range(3):
  delay = max(0, next_request - time.monotonic())
  if time.monotonic() + delay + 100 >= deadline:
   break
  if delay:
   print(f'Waiting {delay:.0f}s before next request', flush=True)
   time.sleep(delay)
  try:
   req = urllib.request.Request(url, headers={'User-Agent':'MovieMatchCatalog/2.0 (https://github.com/samchatsgpt-cloud/moviematch)','Accept':'application/sparql-results+json'})
   with urllib.request.urlopen(req, timeout=90) as r:
    data = json.load(r)
   next_request = time.monotonic() + 65
   break
  except urllib.error.HTTPError as e:
   print(f'{year}: HTTP {e.code}', flush=True)
   if e.code not in (429, 500, 502, 503, 504):
    break
   next_request = time.monotonic() + max(retry_delay(e.headers.get('Retry-After')), 65 * (attempt + 1))
  except (OSError, ValueError) as e:
   print(f'{year}: {e}', flush=True)
   next_request = time.monotonic() + 65 * (attempt + 1)
 if data is None:
  print('Stopping after unsuccessful requests; preserving progress.', flush=True)
  break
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
 print(f'{year}: {len(rows)} unique movies total', flush=True)
 if rows:
  save()
if not rows:
 raise SystemExit('No movies retrieved; try again after the service recovers.')
save()
print(f'Catalog saved: {len(rows)} unique movies. Run again to expand further.', flush=True)
