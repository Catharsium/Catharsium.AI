#!/usr/bin/env python3
"""Rekenkern van de skill `food`. Praat niet met internet; leest en schrijft alleen in Cooking/_Nutrition.

  food.py find    --cooking DIR NAAM...            zoek in recepten, producten en eerdere aankopen
  food.py parse   tekst.txt                        lees de tabel Voedingswaarden van ah.nl (controle, slaat niets op)
  food.py product --cooking DIR product.json [--year J]   voedingswaarden toevoegen of bijwerken in nutrition-J.js
  food.py confirm --cooking DIR ID... [--year J]   waarden van een eerder jaar gelden ook in jaar J
  food.py check   --cooking DIR eten.json          reken uit zonder op te slaan
  food.py log     --cooking DIR eten.json          leg vast wat er is gegeten (alles of niets)
  food.py remove  --cooking DIR ID...              haal regels uit het logboek
  food.py day     --cooking DIR [--date D]         een dag met alle regels en het totaal
  food.py report  --cooking DIR [--from D] [--to D]   overzicht over een periode
Alle uitvoer is JSON op stdout. Bestandsformaten staan in references/formats.md.
"""
import argparse, datetime as dt, json, os, re, sys, unicodedata

FIELDS = ['kcal', 'fat', 'saturated', 'carbs', 'sugars', 'fiber', 'protein', 'salt']
MEALS = ['ontbijt', 'lunch', 'avondeten', 'tussendoor']
FRAC = {'½': .5, '¼': .25, '¾': .75, '⅓': 1 / 3, '⅔': 2 / 3}
SPOONS = {'eetlepel': 15, 'theelepel': 5, 'pul': 600}          # ml; pul = zijn grote IKEA-pul
SALTY = re.compile(r'zout|bouillon|soja|ketjap|vissaus|trassi', re.I)
HEAD = {'nutrition': '// Voedingswaarden per 100 g of 100 ml, geldig voor {y}. Wordt bijgehouden door de skill food.',
        'log': '// Wat er is gegeten en gedronken in week {w}. Waarden worden berekend met nutrition-JJJJ.js. Wordt bijgehouden door de skill food.'}

class Fout(Exception):
    def __init__(s, **info): s.info = info

def load_json(p, d):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except FileNotFoundError: return d
def read_js(p, d):
    """Leest het deel na de laatste toekenning: `window.X = {...};`"""
    try:
        with open(p, encoding='utf-8') as f: t = f.read()
    except FileNotFoundError: return d
    m = re.search(r'^window\.[^\n]* = (?=[\[{]\n)', t, re.M)
    if not m: raise Fout(error=f'{os.path.basename(p)} heeft niet de verwachte opbouw; niets gewijzigd')
    return json.loads(t[m.end():].rstrip().rstrip(';'))
def write_js(p, head, assign, data):
    dump = lambda x: json.dumps(x, ensure_ascii=False)
    if isinstance(data, list): body = '[\n' + ',\n'.join(dump(r) for r in data) + '\n]'
    else: body = '{\n' + ',\n'.join(f'{dump(k)}: {dump(v)}' for k, v in data.items()) + '\n}'
    os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: f.write(f'{head}\n{assign} = {body};\n')
    if read_js(tmp, None) != json.loads(json.dumps(data)): os.remove(tmp); raise Fout(error=f'{p} kon niet goed worden weggeschreven; niets gewijzigd')
    os.replace(tmp, p)

def norm(t):
    t = ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()

def week(date):
    """'2027-01-01' -> '2026-W53' (ISO: maandag tot en met zondag; rond nieuwjaar kan het jaar afwijken)"""
    y, w, _ = dt.date.fromisoformat(date).isocalendar(); return f'{y}-W{w:02d}'
def log_order(r): return r['date'], r.get('time') or '99', int(r['id'].split('-')[1])

class Store:
    def __init__(s, cooking):
        s.dir = os.path.join(cooking, '_Nutrition'); g = os.path.join(cooking, '_Groceries')
        s.years = {}
        if os.path.isdir(s.dir):
            for f in os.listdir(s.dir):
                m = re.match(r'^nutrition-(\d{4})\.js$', f)
                if m: s.years[int(m[1])] = read_js(os.path.join(s.dir, f), {})
        s.weeks = {}                                           # logboek per ISO-week, alleen de weken die er zijn
        if os.path.isdir(s.dir):
            for f in sorted(os.listdir(s.dir)):
                m = re.match(r'^food-log-(\d{4}-W\d\d)\.js$', f)
                if m: s.weeks[m[1]] = read_js(os.path.join(s.dir, f), [])
        s.log = sorted((r for w in s.weeks.values() for r in w), key=log_order)
        s.recipes = load_json(os.path.join(g, 'recipes.json'), {})
        s.families = load_json(os.path.join(g, 'products.json'), {})
        s.history = load_json(os.path.join(g, 'history.json'), {}).get('products', {})
        s.fam_of = {p['id']: f for f, fam in s.families.items() for p in fam['products']}
    def put_year(s, y):
        write_js(os.path.join(s.dir, f'nutrition-{y}.js'), HEAD['nutrition'].format(y=y), f'window.NUTRITION = window.NUTRITION || {{}}; window.NUTRITION["{y}"]', s.years[y])
    def put_log(s):
        """Schrijft alleen de weken die veranderd zijn; geeft hun bestandsnamen."""
        s.log.sort(key=log_order); new = {w: [] for w in s.weeks}; files = []
        for r in s.log: new.setdefault(week(r['date']), []).append(r)
        for w, rows in new.items():
            if rows == s.weeks.get(w): continue
            f = f'food-log-{w}.js'; files.append(f)
            write_js(os.path.join(s.dir, f), HEAD['log'].format(w=w), f'window.FOOD_LOG = window.FOOD_LOG || {{}}; window.FOOD_LOG["{w}"]', rows)
        s.weeks = new; return files

    def product(s, pid, year):
        """(id, product, jaar). Eigen jaar eerst, dan het dichtstbijzijnde eerdere, dan latere jaar.
        Een andere verpakking uit dezelfde productfamilie van groceries telt als hetzelfde product."""
        ids = [pid] + ([p['id'] for p in s.families[s.fam_of[pid]]['products'] if p['id'] != pid] if pid in s.fam_of else [])
        order = sorted(s.years, key=lambda y: (y != year, y > year, abs(y - year)))
        for i in ids:
            for y in order:
                if i in s.years[y]: return i, s.years[y][i], y
        return None
    def by_name(s, name, year):
        n = norm(name); seen = {}
        for y in sorted(s.years, key=lambda y: (y != year, y > year, abs(y - year))):
            for i, p in s.years[y].items(): seen.setdefault(i, p)
        return [i for i, p in seen.items() if n in [norm(x) for x in [p['name']] + p.get('aliases', [])]]

# ---------- voedingswaarden lezen
def number(t, thousands=False):
    t = t.strip()
    if ',' in t: return float(t.replace('.', '').replace(',', '.'))
    if thousands and re.match(r'^\d{1,3}\.\d{3}$', t): return float(t.replace('.', ''))
    return float(t)
def parse_table(text):
    """Tabel Voedingswaarden van ah.nl, als platte tekst of als markdown. Voorbeeld: 'Energie1.627 kJ (384 kcal)'."""
    t = re.sub(r'[|*\xa0]', ' ', text); t = re.sub(r'[ \t]+', ' ', t)
    m = re.search(r'Per ([\d.,]+) ?(milliliter|gram|ml\b|g\b)', t, re.I)
    if not m: raise Fout(error="geen 'Per 100 Gram' of 'Per 100 Milliliter' gevonden; geen voedingswaardetabel?")
    factor = 100 / number(m[1]); out = {'per': 'ml' if m[2].lower().startswith('m') else 'g', 'per100': {}}; t = t[m.end():]
    N = r'\s*(?:<|&lt;|minder dan)?\s*([\d.,]*\d)\s*'
    e = re.search(r'Energie\s*:?' + N + r'kJ\s*\(?/?' + N + 'kcal', t, re.I) or re.search(r'Energie\s*:?()' + N + 'kcal', t, re.I)
    if e: out['per100']['kcal'] = number(e[2], True)
    if e and e[1]: out['kj'] = round(number(e[1], True) * factor, 1)
    for k, w in {'fat': r'(?<!verzadigd )\bVet(?:ten)?', 'saturated': r'waarvan verzadigde?(?: vet\w*)?', 'carbs': r'Koolhydraten', 'sugars': r'waarvan suikers',
                 'fiber': r'(?:Voedings)?vezels?', 'protein': r'Eiwit(?:ten)?', 'salt': r'\bZout'}.items():
        m = re.search(w + r'\s*:?' + N + r'(m?g)(?![a-z])', t, re.I)
        out['per100'][k] = number(m[1]) / (1000 if m[2].lower() == 'mg' else 1) if m else None
    out['per100'] = {k: None if out['per100'].get(k) is None else round(out['per100'][k] * factor, 3) for k in FIELDS}
    if re.search(r'gelden voor het bereide product', text, re.I): out['prepared'] = True
    m = re.search(r'Portiegrootte:?\W*([\d.,]+) ?(gram|milliliter)', text, re.I)
    if m: out['serving'] = {'amount': number(m[1]), 'unit': 'ml' if m[2].lower() == 'milliliter' else 'g'}
    return out
def verify(p):
    """Fouten houden opslaan tegen, waarschuwingen niet."""
    v = p['per100']; g = lambda k: v.get(k) or 0; bad, warn = [], []
    if v.get('kcal') is None: bad.append('kcal ontbreekt')
    for k in FIELDS:
        if v.get(k) is not None and v[k] < 0: bad.append(f'{k} is negatief')
    if g('saturated') > g('fat') + .05 and v.get('fat') is not None: bad.append('verzadigd vet is hoger dan vet')
    if g('sugars') > g('carbs') + .05 and v.get('carbs') is not None: bad.append('suikers zijn hoger dan koolhydraten')
    if p['per'] == 'g' and g('fat') + g('carbs') + g('fiber') + g('protein') + g('salt') > 105: bad.append('samen meer dan 100 g per 100 g')
    if g('kcal') > 905: bad.append('meer dan 900 kcal per 100 kan niet')
    if p.get('kj') and abs(p['kj'] / 4.184 - g('kcal')) > max(5, .06 * g('kcal')): warn.append(f"kJ en kcal passen niet bij elkaar ({p['kj']} kJ, {g('kcal')} kcal)")
    est = 9 * g('fat') + 4 * g('carbs') + 4 * g('protein') + 2 * g('fiber')
    if abs(est - g('kcal')) > max(15, .15 * g('kcal')): warn.append(f"kcal {g('kcal')} wijkt af van wat vet, koolhydraten en eiwit samen geven ({est:.0f}); klopt bij alcohol of zoetstoffen, anders nakijken")
    miss = [k for k in FIELDS if v.get(k) is None and k != 'kcal']
    if miss: warn.append('onbekend: ' + ', '.join(miss))
    if p.get('prepared'): warn.append('waarden gelden voor het bereide product: leg de bereide hoeveelheid vast')
    return bad, warn

# ---------- hoeveelheden
def lead_num(t):
    m = re.match(r'^\s*(\d+(?:[.,]\d+)?)?\s*([½¼¾⅓⅔])?\s*', t)
    if not (m[1] or m[2]): return None, t.strip()
    return float((m[1] or '0').replace(',', '.')) + FRAC.get(m[2], 0), t[m.end():].strip()
def convert(s, pid, p, amount, unit, asked=None):
    """Naar de eenheid van het product (g of ml). Geeft None als de maat onbekend is."""
    unit = (unit or 'stuk').lower(); per = p['per']
    unit = {'gram': 'g', 'milliliter': 'ml', 'stuks': 'stuk', 'plakken': 'plak', 'plakjes': 'plak', 'plakje': 'plak', 'sneetje': 'snee', 'sneetjes': 'snee', 'sneeën': 'snee',
            'eetlepels': 'eetlepel', 'el': 'eetlepel', 'theelepels': 'theelepel', 'tl': 'theelepel', 'glazen': 'glas', 'pullen': 'pul', 'tenen': 'teen', 'porties': 'portie'}.get(unit, unit)
    if unit in ('kg', 'l'): amount, unit = amount * 1000, {'kg': 'g', 'l': 'ml'}[unit]
    if unit == per: return amount
    if unit in p.get('measures', {}): return amount * p['measures'][unit]
    if unit in ('g', 'ml'):
        d = p.get('density')                                   # gram per ml
        return None if not d else amount / d if per == 'ml' else amount * d
    for i in (asked, pid):                                     # gewicht per stuk of teen, al bekend bij groceries
        fam = s.families.get(s.fam_of.get(i), {}); c = fam.get('convert', {}); f = {'stuk': 'stuks'}.get(unit, unit)
        if f in c and fam['unit'] == per: return amount * c[f]
    if unit in SPOONS: return convert(s, pid, p, amount * SPOONS[unit], 'ml') if per == 'ml' or p.get('density') else None
    return None

def take(s, pid, amount, unit, year, label, miss):
    """Eén ingrediënt naar [id, hoeveelheid in g of ml, eenheid]; wat ontbreekt gaat naar miss."""
    hit = s.product(pid, year)
    if not hit:
        miss.append({'need': 'product', 'id': pid, 'name': label or s.history.get(pid, {}).get('name')}); return None
    i, p, _ = hit; v = convert(s, i, p, amount, unit, pid)
    if v is None:
        miss.append({'need': 'measure', 'id': i, 'name': p['name'], 'unit': unit or 'stuk', 'per': p['per'], 'known': p.get('measures', {})}); return None
    return {'p': i, 'n': v, 'u': p['per']}

def merge(items):
    out = {}
    for x in items:
        k = (x['p'], x['u'])
        if k in out: out[k]['n'] += x['n']
        else: out[k] = dict(x)
        if x.get('est'): out[k]['est'] = True
    return list(out.values())

def recipe_items(s, rel, year, miss, notes):
    """Alle ingrediënten van een recept-PDF (via recipes.json van groceries), voor het hele recept."""
    r = s.recipes[rel]; items = []
    for n in r['needs']:
        if n['product'] is None or n['amount'] is None: miss.append({'need': 'recipe_line', 'recipe': rel, 'name': n['name'], 'text': n['text']}); continue
        x = take(s, n['product'], n['amount'], n['unit'], year, n['name'], miss)
        items.append(x and {**x, **({'est': True} if 'geschat' in n['text'] else {})})
    def named(name, amount, unit):
        ids = s.by_name(name, year)
        if ids: items.append(take(s, ids[0], amount, unit, year, name, miss)); return True
        return False
    for sp in r['spices']:
        if named(sp['name'], sp['grams'], 'g'): continue
        if SALTY.search(sp['name']): miss.append({'need': 'product', 'name': sp['name'], 'why': 'telt mee voor zout'})
        else: notes.append(f"{sp['name']} {sp['grams']:g} g niet meegeteld")
    for t in r['from_stock']:
        v, rest = lead_num(t); w = rest.split(' ', 1)
        if v is not None and len(w) == 2 and (w[0].lower() in ('g', 'gram', 'ml', 'eetlepel', 'eetlepels', 'theelepel', 'theelepels')): unit, name = w[0], w[1]
        else: unit, name = 'stuk', rest
        if norm(name) in ('water', 'kraanwater', 'kokend water'): continue
        if v is None and not SALTY.search(name): notes.append(f'{name} zonder hoeveelheid niet meegeteld'); continue
        if v is None: miss.append({'need': 'recipe_line', 'recipe': rel, 'name': name, 'text': t}); continue
        if not named(name, v, unit): miss.append({'need': 'product', 'name': name, 'amount': t})
    return [x for x in items if x]

def search(s, name, year):
    """Exacte namen gaan voor. Is alleen een product exact ("cornflakes"), dan doen recepten die zo beginnen ("Cornflakes met melk") ook mee."""
    n = norm(name); w = n.split(); score = lambda names: 2 if n in names else 1 if any(all(re.search(r'\b' + re.escape(x), m) for x in w) for m in names) else 0
    out, prefix = [], []
    for k, r in s.recipes.items():
        names = [norm(r['title'] or ''), norm(os.path.splitext(os.path.basename(k))[0])]; h = {'kind': 'recipe', 'id': k, 'title': r['title'], 'portions': r['portions']}
        out.append((score(names), h))
        if n and any(x.startswith(n + ' ') for x in names): prefix.append(h)
    seen = set()
    for y in sorted(s.years, key=lambda y: (y != year, y > year, abs(y - year))):
        for i, p in s.years[y].items():
            if i in seen: continue
            seen.add(i); out.append((score([norm(x) for x in [p['name']] + p.get('aliases', [])]), {'kind': 'product', 'id': i, 'name': p['name'], 'per': p['per'], 'measures': p.get('measures', {}), 'year': y}))
    best = [h for sc, h in out if sc == 2]
    if best and all(h['kind'] == 'product' for h in best): return prefix + best
    return best or [h for sc, h in out if sc]
def cmd_find(s, a):
    out = {}; year = a.year
    for name in a.items:
        e = {'found': search(s, name, year)}; w = norm(name).split(); has = {h['id'] for h in e['found']}
        b = [{'id': i, 'name': p['name'], 'size': p.get('size'), 'times': len(p['buys']), 'last': p['buys'][-1]['date']} for i, p in s.history.items()
             if i not in has and all(x in norm(p['name']) for x in w)]
        if b: e['bought_without_nutrition'] = sorted(b, key=lambda x: (x['last'], x['times']), reverse=True)[:8]
        out[name] = e
    return out

# ---------- invoer
def cmd_product(s, a):
    new = load_json(a.file, None); out = {'year': a.year, 'saved': {}}; rows = new if isinstance(new, list) else [new]
    if not new: raise Fout(error='leeg of onbekend bestand')
    y = s.years.setdefault(a.year, {}); ready = {}
    for p in rows:
        p = dict(p); pid = p.pop('id', None)
        if not pid or not re.match(r'^(wi\d+|[a-z]+:[a-z0-9-]+)$', pid): raise Fout(error=f'id {pid!r}: gebruik wi123 voor ah.nl of bron:naam, zoals nevo:ei-gekookt')
        old = s.product(pid, a.year) if pid in {i for v in s.years.values() for i in v} else None
        if 'text' in p: t = parse_table(p.pop('text')); p = {**t, **p, 'per100': {**t['per100'], **p.get('per100', {})}}; srv = p.pop('serving', None)
        else: srv = p.pop('serving', None)
        base = {k: v for k, v in (old[1] if old else {}).items() if k in ('name', 'aliases', 'measures', 'density', 'source', 'url', 'estimate')}
        if 'per100' not in p and old and old[2] == a.year: base = dict(old[1])          # alleen een maat of alias aanvullen
        m = {**base, **p}; m['aliases'] = sorted(set(base.get('aliases', [])) | set(p.get('aliases', []))); m['measures'] = {**base.get('measures', {}), **p.get('measures', {})}
        if srv and srv['unit'] == m.get('per'): m['measures'].setdefault('portie', srv['amount'])
        for k in ('name', 'per', 'per100', 'source'):
            if not m.get(k): raise Fout(error=f'{pid}: {k} ontbreekt')
        if m['per'] not in ('g', 'ml'): raise Fout(error=f"{pid}: per moet g of ml zijn")
        m['per100'] = {k: m['per100'].get(k) for k in FIELDS}; bad, warn = verify(m); m.pop('kj', None)
        if bad: raise Fout(error=f'{pid}: ' + '; '.join(bad), read=m['per100'])
        if 'per100' in p or not m.get('checked'): m['checked'] = p.get('checked', str(dt.date.today()))
        for k in ('aliases', 'measures'):
            if not m[k]: m.pop(k)
        keys = ['name', 'aliases', 'per', 'per100', 'measures', 'density', 'prepared', 'estimate', 'source', 'url', 'checked', 'note']
        m = {k: m[k] for k in keys if m.get(k) not in (None, False)}; info = {'per': m['per'], 'per100': m['per100'], 'measures': m.get('measures', {}), 'warnings': warn}
        if old:
            diff = {k: [old[1]['per100'].get(k), m['per100'][k]] for k in FIELDS if old[1]['per100'].get(k) != m['per100'][k]}
            if diff:
                info['changed_from'] = {'year': old[2], 'values': diff}
                if old[2] == a.year: info['log_lines_recalculated'] = sum(any(x['p'] == pid for x in r['items']) for r in s.log if r['date'][:4] == str(a.year))
        ready[pid] = m; out['saved'][pid] = info
    y.update(ready); s.put_year(a.year); return out
def cmd_confirm(s, a):
    y = s.years.setdefault(a.year, {}); done = []
    for pid in a.items:
        hit = s.product(pid, a.year)
        if not hit: raise Fout(error=f'{pid} is onbekend')
        y[hit[0]] = {**hit[1], 'checked': str(dt.date.today())}; done.append(hit[0])
    s.put_year(a.year); return {'year': a.year, 'confirmed': done}

def resolve(s, e, miss):
    """Eén regel uit eten.json naar een logregel."""
    date = e.get('date') or str(dt.date.today()); dt.date.fromisoformat(date); year = int(date[:4]); notes = []
    if date > str(dt.date.today()): raise Fout(error=f'{date} ligt in de toekomst')
    if e.get('time') and not re.match(r'^\d\d:\d\d$', e['time']): raise Fout(error='time moet UU:MM zijn')
    if e.get('meal') and e['meal'] not in MEALS: raise Fout(error=f"meal moet een van {MEALS} zijn")
    flag = lambda t, x: t and {**t, **({'est': True} if x.get('est') else {})}
    if 'items' in e:
        kind, name = 'los', e['what']; items = [flag(take(s, x['p'], x['amount'], x.get('unit'), year, x.get('name'), miss), x) for x in e['items']]
    else:
        hits = [h for h in search(s, e['what'], year) if not e.get('kind') or h['kind'] == e['kind']] if not e.get('id') else search_id(s, e['id'], year)
        if len(hits) > 1:                                      # met hoeveelheid is het een los product, anders het recept
            own = [h for h in hits if (h['kind'] == 'product') == (e.get('amount') is not None)]
            if len(own) == 1: hits = own
        if len(hits) != 1: miss.append({'need': 'choice' if hits else 'unknown', 'what': e.get('what') or e['id'], 'options': [{k: h[k] for k in ('kind', 'id')} for h in hits]}); return None
        h = hits[0]; kind = {'recipe': 'recept', 'product': 'product'}[h['kind']]
        if h['kind'] == 'product':
            name = h['name']
            if e.get('amount') is None: miss.append({'need': 'amount', 'what': name, 'per': h['per'], 'measures': h['measures']}); return None
            items = [flag(take(s, h['id'], e['amount'], e.get('unit'), year, name, miss), e)]
        else:
            if not h['portions']: miss.append({'need': 'portions', 'what': h['id']}); return None
            if 'whole' in e: portions = float(e['whole']) * h['portions']   # deel van het hele gerecht: 'halve preitaart'
            else: portions = float(e.get('portions', 1))
            f = portions / h['portions']; name = h['title']; items = recipe_items(s, h['id'], year, miss, notes)
            items = [x and {**x, 'n': x['n'] * f} for x in items]
    items = merge([x for x in items if x])
    for c in e.get('change', []):                              # afwijking van deze keer: hoeveelheid die echt is gegeten
        x = take(s, c['p'], c['amount'], c.get('unit'), year, c.get('name'), miss)
        if x: items = [i for i in items if i['p'] != x['p']] + ([x] if x['n'] > 0 else [])
    for x in items: x['n'] = round(x['n'], 2)
    row = {'date': date, 'time': e.get('time'), 'meal': e.get('meal'), 'name': name, 'kind': kind}
    if kind == 'recept': row['portions'] = round(portions, 3)
    if e.get('change'): row['changed'] = True
    if e.get('note'): row['note'] = e['note']
    row['items'] = items; return row, notes
def search_id(s, i, year):
    if i in s.recipes: return [{'kind': 'recipe', 'id': i, 'title': s.recipes[i]['title'], 'portions': s.recipes[i]['portions']}]
    h = s.product(i, year)
    return [{'kind': 'product', 'id': h[0], 'name': h[1]['name'], 'per': h[1]['per'], 'measures': h[1].get('measures', {})}] if h else []

# ---------- uitrekenen
def total(s, items, year):
    """Totaal, plus per voedingsstof welke producten geen waarde hebben (dan is het totaal een ondergrens)."""
    t = dict.fromkeys(FIELDS, 0.0); unknown = {}; est = 0.0; old = set(); parts = []
    for x in items:
        hit = s.product(x['p'], year)
        if not hit: raise Fout(error=f"{x['p']} staat in het logboek maar niet in nutrition-{year}.js")
        i, p, y = hit; n = x['n'] if x['u'] == p['per'] else convert(s, i, p, x['n'], x['u'])
        if n is None: raise Fout(error=f"{p['name']}: kan {x['u']} niet omrekenen naar {p['per']}; density ontbreekt")
        if y != year: old.add(i)
        v = {k: None if p['per100'][k] is None else p['per100'][k] * n / 100 for k in FIELDS}
        for k in FIELDS:
            if v[k] is None: unknown.setdefault(k, []).append(p['name'])
            else: t[k] += v[k]
        if p.get('estimate') or x.get('est'): est += v['kcal']
        parts.append({'id': i, 'name': p['name'], 'amount': f"{x['n']:g} {x['u']}", **{k: v[k] for k in FIELDS}})
    return t, unknown, est, old, parts
def rnd(t): return {k: None if v is None else round(v) if k == 'kcal' else round(v, 2 if k == 'salt' else 1) for k, v in t.items()}
def add(a, b): return {k: a[k] + b[k] for k in FIELDS}
def cmd_check(s, a, save=False):
    rows = load_json(a.file, None); rows = rows if isinstance(rows, list) else [rows]; miss, ready = [], []
    if not rows or rows == [None]: raise Fout(error='leeg of onbekend bestand')
    for e in rows:
        r = resolve(s, e, miss)
        if r: ready.append(r)
    if miss:
        uniq = []; [uniq.append(m) for m in miss if m not in uniq]
        raise Fout(error='niets opgeslagen: nog niet alles is bekend', missing=uniq)
    out = []; old = set()
    for r, notes in ready:
        t, unk, est, o, parts = total(s, r['items'], int(r['date'][:4])); old |= o
        if save:
            nr = max([int(x['id'].split('-')[1]) for x in s.log if x['date'] == r['date']] or [0]) + 1
            r = {'id': r['date'].replace('-', '') + f'-{nr}', **r}; s.log.append(r)
        e = {'id': r.get('id'), 'date': r['date'], 'name': r['name'], 'total': rnd(t), 'items': [{'name': p['name'], 'amount': p['amount'], 'kcal': round(p['kcal'])} for p in parts]}
        if unk: e['lower_bound_for'] = unk
        if est: e['estimated_kcal'] = round(est)
        if notes: e['notes'] = notes
        out.append(e)
    res = {'logged' if save else 'preview': out}
    if save: res['files'] = s.put_log()
    if old: res['values_from_other_year'] = sorted(old)
    if save: res['day_totals'] = {d: day(s, d)['total'] for d in sorted({r['date'] for r, _ in ready})}
    return res
def cmd_log(s, a): return cmd_check(s, a, True)
def cmd_remove(s, a):
    gone = [r for r in s.log if r['id'] in a.items]; nf = [i for i in a.items if i not in {r['id'] for r in gone}]
    s.log = [r for r in s.log if r['id'] not in a.items]; return {'removed': gone, 'not_found': nf, 'files': s.put_log()}
def day(s, d):
    t = dict.fromkeys(FIELDS, 0.0); lines = []; unk = {}; est = 0
    for r in (r for r in s.log if r['date'] == d):
        x, u, e, _, parts = total(s, r['items'], int(d[:4])); t = add(t, x); est += e
        for k, v in u.items(): unk[k] = sorted(set(unk.get(k, [])) | set(v))
        lines.append({'id': r['id'], 'time': r.get('time'), 'meal': r.get('meal'), 'name': r['name'], 'portions': r.get('portions'), **rnd(x), 'items': [f"{p['name']} {p['amount']}" for p in parts]})
    return {'date': d, 'lines': lines, 'total': rnd(t), 'raw': t, 'lower_bound_for': unk, 'estimated_kcal': round(est)}
def cmd_day(s, a): d = day(s, a.date); d.pop('raw'); return d
def cmd_report(s, a):
    to = a.to or str(dt.date.today()); fr = a.frm or str(dt.date.fromisoformat(to) - dt.timedelta(days=6))
    days = sorted({r['date'] for r in s.log if fr <= r['date'] <= to}); tot = dict.fromkeys(FIELDS, 0.0); per, src, meals, unk, est = [], {}, {}, {}, 0
    for d in days:
        x = day(s, d); tot = add(tot, x['raw']); est += x['estimated_kcal']; per.append({'date': d, 'lines': len(x['lines']), **x['total']})
        for k, v in x['lower_bound_for'].items(): unk[k] = sorted(set(unk.get(k, [])) | set(v))
        for r in (r for r in s.log if r['date'] == d):
            t, _, _, _, parts = total(s, r['items'], int(d[:4])); m = r.get('meal') or 'onbekend'; meals[m] = meals.get(m, 0) + t['kcal']
            for p in parts:
                e = src.setdefault(p['id'], {'name': p['name'], **dict.fromkeys(FIELDS, 0.0)})
                for k in FIELDS: e[k] += p[k] or 0
    span = (dt.date.fromisoformat(to) - dt.date.fromisoformat(fr)).days + 1; n = len(days)
    if not n: return {'from': fr, 'to': to, 'days_logged': 0}
    top = {k: [{'name': e['name'], 'amount': rnd({k: e[k]})[k], 'pct': round(100 * e[k] / tot[k])} for e in sorted(src.values(), key=lambda e: -e[k])[:5] if e[k] > 0] for k in FIELDS if tot[k]}
    return {'from': fr, 'to': to, 'days_logged': n, 'days_in_period': span, 'average_per_logged_day': rnd({k: v / n for k, v in tot.items()}), 'days': per,
            'biggest_sources': top, 'kcal_by_meal': {k: round(v) for k, v in sorted(meals.items(), key=lambda x: -x[1])}, 'lower_bound_for': unk, 'estimated_kcal_pct': round(100 * est / tot['kcal']) if tot['kcal'] else 0}

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True); now = dt.date.today()
    sub.add_parser('parse').add_argument('file')
    for n in ('find', 'product', 'confirm', 'check', 'log', 'remove', 'day', 'report'):
        p = sub.add_parser(n); p.add_argument('--cooking', required=True)
        if n in ('find', 'product', 'confirm'): p.add_argument('--year', type=int, default=now.year)
        if n in ('find', 'confirm', 'remove'): p.add_argument('items', nargs='+')
        if n in ('product', 'check', 'log'): p.add_argument('file')
        if n == 'day': p.add_argument('--date', default=str(now))
        if n == 'report': p.add_argument('--from', dest='frm'); p.add_argument('--to')
    a = ap.parse_args(); code = 0
    try:
        if a.cmd == 'parse':
            with open(a.file, encoding='utf-8') as f: out = parse_table(f.read())
            out['errors'], out['warnings'] = verify(out)
        else: out = globals()['cmd_' + a.cmd](Store(a.cooking), a)
    except Fout as e: out, code = e.info, 1
    except (ValueError, KeyError) as e: out, code = {'error': f'{type(e).__name__}: {e}'}, 1
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1); print(); sys.exit(code)
if __name__ == '__main__': main()
