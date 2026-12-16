#!/usr/bin/env python3
"""Rekenkern van de skill `groceries`. Praat niet met internet; leest en schrijft alleen JSON in _Groceries.

  groceries.py recipes  --cooking DIR            lees nieuwe/gewijzigde recept-PDF's in (recipes.json)
  groceries.py add      --cooking DIR RECEPT...  zet gerechten op de lijst (naam of deel van de naam; RECEPT*2 = dubbel)
  groceries.py remove   --cooking DIR RECEPT...  haal gerechten van de lijst
  groceries.py loose    --cooking DIR FAMILIE AANTAL   los product (0 = weghalen), in de eenheid van de familie
  groceries.py refresh  --cooking DIR zoek.json  werk prijzen/verkrijgbaarheid bij uit de uitvoer van het zoekscript
  groceries.py plan     --cooking DIR [--cart mandje.json]   bereken verpakkingen, wijzigingen en vragen
  groceries.py placed   --cooking DIR voor.json na.json   leg vast wat de skill in het mandje heeft gezet
  groceries.py stock    --cooking DIR FAMILIE AANTAL [--until JJJJ-MM-DD]   wat er in huis is (0 = op)
  groceries.py answer   --cooking DIR SLEUTEL JSONWAARDE [--note TEKST] [--source gebruiker|aankopen]
  groceries.py family   --cooking DIR familie.json       productfamilie toevoegen of aanvullen
  groceries.py close    --cooking DIR            bestelling gedaan: bewaar restjes, maak de lijst leeg
Alle uitvoer is JSON op stdout.
"""
import argparse, datetime as dt, hashlib, itertools, json, math, os, re, sys

TODAY = dt.date.today()
FRAC = {'½': .5, '¼': .25, '¾': .75, '⅓': 1/3, '⅔': 2/3}
UNITS = {'gram': 'g', 'g': 'g', 'kilogram': 'kg', 'kg': 'kg', 'milliliter': 'ml', 'ml': 'ml', 'liter': 'l', 'l': 'l',
         'teen': 'teen', 'tenen': 'teen', 'rol': 'stuks', 'rollen': 'stuks', 'stuk': 'stuks', 'stuks': 'stuks', 'bollen': 'stuks', 'bol': 'stuks'}
DEFAULT_RULES = {
    'min_saving_eur': 0.50,     # een grotere verpakking moet netto minstens dit opleveren
    'min_saving_pct': 10,       # en minstens dit percentage van de prijs
    'max_waste_pct': 10,        # zoveel van de aankoop mag naar verwachting weggegooid worden
    'cheap_upgrade_eur': 0.25,  # kost groter hooguit dit meer en blijft de rest lang goed: gewoon doen
    'long_open_days': 14,       # vanaf hier geldt een aangebroken rest als lang goed
    'auto_ratio': 3,            # rest tot 3x wat nodig is: zelf beslissen als het voordelig is
    'ask_ratio': 8,             # rest tot 8x: vragen; daarboven alleen als het verbruik bekend is
    'pantry_days': 180,         # voorraadkast: aangebroken minstens zo lang goed
    'horizon_days': 365,        # zo ver vooruit mag er hooguit voorraad gekocht worden
}

def load(p, d):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except FileNotFoundError: return d
def save(p, o):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f, ensure_ascii=False, indent=1, sort_keys=False); f.write('\n')
    os.replace(tmp, p)

class Store:
    def __init__(s, cooking):
        s.cooking = cooking; s.dir = os.path.join(cooking, '_Groceries'); os.makedirs(s.dir, exist_ok=True)
        g = lambda n, d: load(os.path.join(s.dir, n + '.json'), d)
        s.recipes = g('recipes', {}); s.products = g('products', {})
        s.list = g('list', {'dishes': [], 'loose': {}, 'placed': {}, 'not_needed': []})
        s.prefs = g('preferences', {'rules': {}, 'families': {}, 'always_in_stock': [], 'stock': [], 'answers': {}})
        s.history = g('history', {'products': {}, 'families': {}})
        s.rules = {**DEFAULT_RULES, **s.prefs.get('rules', {})}
        s.by_id = {p['id']: (f, p) for f, fam in s.products.items() for p in fam['products'] + fam.get('other', [])}
    def put(s, *names):
        for n in names:
            o = {'recipes': s.recipes, 'products': s.products, 'list': s.list, 'preferences': s.prefs}[n]
            save(os.path.join(s.dir, n + '.json'), o)

# ---------- hoeveelheden
def num(t):
    t = t.strip(); m = re.match(r'^(\d+(?:[.,]\d+)?)?\s*([½¼¾⅓⅔])?', t)
    if not m or not (m.group(1) or m.group(2)): return None, t
    v = float((m.group(1) or '0').replace(',', '.')) + FRAC.get(m.group(2), 0)
    return v, t[m.end():].strip()
def qty(text):
    """'3 uien, 300 g' -> (300,'g'); '6 tenen' -> (6,'teen'); '½ citroen' -> (.5,'stuks'). Gewicht gaat voor aantal."""
    best = None
    for part in re.split(r',\s+', re.sub(r'\s+', ' ', text.replace(' ', ' '))):
        v, rest = num(part)
        if v is None: continue
        w = rest.split(' ')[0].lower() if rest else 'stuks'; u = UNITS.get(w, 'stuks')
        if u == 'kg': v, u = v * 1000, 'g'
        if u == 'l': v, u = v * 1000, 'ml'
        if best is None or (u in ('g', 'ml') and best[1] not in ('g', 'ml')): best = (v, u)
    return best
def to_family(fam, v, u):
    if u == fam['unit']: return v
    c = fam.get('convert', {})
    return v * c[u] if u in c else None

# ---------- recepten
def parse_pdf(path):
    import pdfplumber
    needs, spices, stock, portions, title = [], [], [], None, None
    with pdfplumber.open(path) as pdf:
        section = None; cols = None; row = None; full = []
        for page in pdf.pages:
            full.append(page.extract_text() or '')
            links = [(a['top'], a['bottom'], a['x0'], re.search(r'/product/(wi\d+)', a.get('uri') or '')) for a in page.hyperlinks]
            lines = {}
            for w in page.extract_words(extra_attrs=['size'], keep_blank_chars=False):
                k = next((y for y in lines if abs(y - w['bottom']) < 2.5), None)
                lines.setdefault(k if k is not None else w['bottom'], []).append(w)
            for y in sorted(lines):
                ws = sorted(lines[y], key=lambda w: w['x0']); txt = ' '.join(w['text'] for w in ws)
                if title is None: title = txt
                if ws[0]['size'] > 13:
                    section = txt.strip(); cols = None; row = None; continue
                if section == 'Boodschappen':
                    if [w['text'] for w in ws] == ['Product', 'Verpakking', 'Nodig', 'Prijs', 'Over']:
                        cols = [ws[0]['x0'], ws[1]['x0'], ws[2]['x0'], ws[3]['x0'] - 12, ws[4]['x0']]; continue
                    if not cols: continue
                    cell = ['', '', '', '', '']
                    for w in ws:
                        i = max(j for j in range(5) if w['x0'] >= cols[j] - 2); cell[i] = (cell[i] + ' ' + w['text']).strip()
                    if '€' in cell[3]:
                        row = cell; mid = (ws[0]['top'] + ws[0]['bottom']) / 2
                        row.append(next((l[3].group(1) for l in links if l[3] and l[0] - 2 <= mid <= l[1] + 2), None)); needs.append(row)
                    elif row and abs(ws[0]['size'] - row_size) < .2 and not txt.startswith(('De prijzen', 'Uit de')):
                        for i in range(5): row[i] = (row[i] + ' ' + cell[i]).strip()
                    else: cols = None
                    row_size = ws[0]['size']
                elif section == 'Kruiden':
                    m = re.match(r'^(.*?) ((?:\d|½|¼|¾).*?(?:lepels?|snuf\w*)) ([\d,]+) g \d+$', txt.replace(' ', ' '))
                    if m: spices.append({'name': m.group(1), 'grams': float(m.group(3).replace(',', '.'))})
    text = '\n'.join(full).replace(' ', ' ')
    m = re.search(r'Voor (\d+) porties?\b', text); portions = int(m.group(1)) if m else None
    m = re.search(r'Uit de voorraad: (.*?)\.(?:\s|$)', text, re.S)
    if m: stock = [x.strip() for x in re.split(r',| en ', re.sub(r'\s+', ' ', m.group(1))) if x.strip()]
    out = []
    for r in needs:
        q = qty(r[2]); out.append({'product': r[5], 'name': r[0], 'amount': q[0] if q else None, 'unit': q[1] if q else None, 'text': r[2]})
    return {'title': title, 'portions': portions, 'needs': out, 'spices': spices, 'from_stock': stock}

def cmd_recipes(s, a=None):
    seen, changed, bad = set(), [], []
    for root, ds, fs in os.walk(s.cooking):
        ds[:] = [d for d in ds if not d.startswith(('_', '.'))]
        for f in sorted(fs):
            if not f.lower().endswith('.pdf'): continue
            p = os.path.join(root, f); rel = os.path.relpath(p, s.cooking).replace(os.sep, '/'); seen.add(rel)
            h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
            if s.recipes.get(rel, {}).get('hash') == h: continue
            r = parse_pdf(p); s.recipes[rel] = {'hash': h, **r}; changed.append(rel)
            if not r['needs'] or any(n['product'] is None or n['amount'] is None for n in r['needs']): bad.append(rel)
    gone = [k for k in s.recipes if k not in seen]
    for k in gone: del s.recipes[k]
    s.put('recipes')
    ids = {n['product'] for r in s.recipes.values() for n in r['needs'] if n['product']}
    return {'recipes': len(s.recipes), 'changed': changed, 'removed': gone, 'check_by_hand': bad,
            'unknown_products': sorted(i for i in ids if i not in s.by_id)}

def find(s, name):
    n = re.sub(r'[^a-z0-9]+', ' ', name.lower()).split()
    hits = [k for k in s.recipes if all(w in re.sub(r'[^a-z0-9]+', ' ', k.lower()) for w in n)]
    return hits
def cmd_add(s, a):
    out = {'added': [], 'unclear': {}}
    for spec in a.items:
        name, _, f = spec.partition('*'); hits = find(s, name)
        if len(hits) != 1: out['unclear'][name] = hits; continue
        f = float(f or 1); d = next((d for d in s.list['dishes'] if d['recipe'] == hits[0]), None)
        if d: d['times'] += f
        else: s.list['dishes'].append({'recipe': hits[0], 'times': f, 'added': str(TODAY)})
        out['added'].append(hits[0])
    s.put('list'); out['dishes'] = s.list['dishes']; return out
def cmd_remove(s, a):
    out = {'removed': [], 'unclear': {}}
    for name in a.items:
        hits = [h for h in find(s, name) if any(d['recipe'] == h for d in s.list['dishes'])]
        if len(hits) != 1: out['unclear'][name] = hits; continue
        s.list['dishes'] = [d for d in s.list['dishes'] if d['recipe'] != hits[0]]; out['removed'].append(hits[0])
    s.put('list'); out['dishes'] = s.list['dishes']; return out
def cmd_loose(s, a):
    if a.family not in s.products: return {'error': f'onbekende familie {a.family}', 'families': sorted(s.products)}
    if a.amount <= 0: s.list['loose'].pop(a.family, None)
    else: s.list['loose'][a.family] = a.amount
    s.put('list'); return {'loose': s.list['loose']}

# ---------- prijzen
def promo_price(price, promo, n):
    """Prijs voor n stuks. Onbekende actie = gewone prijs (en de actie wordt apart gemeld)."""
    p = (promo or '').lower().replace('€', '').replace(',', '.')
    if not p: return price * n, True
    if '2e gratis' in p or '1 + 1 gratis' in p or '1+1 gratis' in p: return price * math.ceil(n / 2), True
    if '2e halve prijs' in p: return price * (n - n // 2 * .5), True
    m = re.search(r'(\d+)\s*\+\s*(\d+) gratis', p)
    if m: b, f = int(m[1]), int(m[2]); return price * (n - n // (b + f) * f), True
    m = re.search(r'(\d+) voor (\d+(?:\.\d+)?)', p)
    if m: k, t = int(m[1]), float(m[2]); return n // k * t + n % k * price, True
    m = re.search(r'(\d+)\s*% korting', p)
    if m: return price * n * (1 - int(m[1]) / 100), True
    return price * n, False

def parse_label(label):
    """'AH Tomaten, 500 gram €1.99, 2 voor €2.99, Biologisch' -> onderdelen"""
    m = re.match(r'^(.*?), (?:Nutri-Score \w, )?([^€]*?)\s*(?:Van €[\d.]+ Voor )?€(\d+(?:\.\d+)?)(.*)$', label)
    if not m: return None
    rest = [x.strip() for x in m[4].split(',') if x.strip()]
    # 'Van €5.54 Voor €4.99, 10% korting': de korting zit al in de prijs
    promo = None if 'Van €' in label else next((x for x in rest if re.search(r'gratis|voor €|halve prijs|korting', x, re.I)), None)
    size = re.sub(r'^per stuk$', '1 stuks', m[2].split(', ')[-1].strip())
    return {'name': m[1], 'size': size, 'price': float(m[3]), 'promo': promo, 'store_only': 'Alleen in de winkel' in rest,
            'unavailable': bool(re.search('uit het assortiment|uitverkocht|niet leverbaar', label, re.I))}
def cmd_refresh(s, a):
    data = load(a.file, {}); out = {'updated': 0, 'price_changes': [], 'candidates': {}, 'missing': []}; found = set()
    for q, rows in data.items():
        for r in rows:
            pid, _, label = r.partition('|'); p = parse_label(label)
            if not p: continue
            found.add(pid)
            if pid in s.by_id:
                o = s.by_id[pid][1]
                if abs(o.get('price', 0) - p['price']) > .004 or o.get('promo') != p['promo']:
                    out['price_changes'].append({'id': pid, 'name': o['name'], 'old': o.get('price'), 'new': p['price'], 'promo': p['promo']})
                o.update(price=p['price'], promo=p['promo'], store_only=p['store_only'], unavailable=p['unavailable'], checked=str(TODAY)); out['updated'] += 1
            else: out['candidates'].setdefault(q, []).append({'id': pid, **p})
    for f, fam in s.products.items():
        if fam.get('query') in data:
            for p in fam['products']:
                if p['id'] not in found: out['missing'].append({'family': f, 'id': p['id'], 'name': p['name']})
    s.put('products'); return out

# ---------- plannen
def stock_for(s, f):
    return sum(x['amount'] for x in s.prefs.get('stock', []) if x['family'] == f and (not x.get('until') or x['until'] >= str(TODAY)))
def keep_days(s, fam, opened):
    d = fam['opened_days'] if opened else fam['sealed_days']
    if fam.get('freezable') and s.prefs.get('freeze_leftovers') is True: d = max(d, 90)
    return min(d, s.rules['horizon_days']) if not fam.get('nonfood') else d
def combos(prods, need, maxpacks):
    caps = [min(maxpacks, max(1, math.ceil(sum(need.values()) / p['amount'])) + 1) for p in prods]
    def rec(i, left):
        if i == len(prods): yield (); return
        for n in range(min(caps[i], left) + 1):
            for r in rec(i + 1, left - n): yield (n,) + r
    return rec(0, maxpacks)
def covers(prods, c, need, base):
    have = {}
    for p, n in zip(prods, c): have[p.get('variant', base)] = have.get(p.get('variant', base), 0) + p['amount'] * n
    short = sum(max(0, q - have.get(v, 0)) for v, q in need.items() if v != base)
    return have.get(base, 0) + 1e-6 >= need.get(base, 0) + short
def choose(s, f, fam, need):
    pref = s.prefs.get('families', {}).get(f, {}); base = fam.get('base_variant', 'gewoon')
    prods = [p for p in fam['products'] if p['id'] not in pref.get('avoid', []) and not p.get('unavailable') and not (p.get('store_only') and s.prefs.get('channel', 'online') == 'online')]
    only = pref.get('only'); prods = [p for p in prods if p['id'] in only] or prods if only else prods
    tot = sum(need.values()); opts = []
    minp = min((p['amount'] for p in prods), default=1); maxpacks = max(4, min(8, math.ceil(tot / minp) + 1))
    for c in combos(prods, need, maxpacks):
        if not any(c) or not covers(prods, c, need, base): continue
        # overbodig pak? dan is dit geen eigen optie, behalve als een actie het goedkoper per stuk maakt
        price = 0; known = True
        for p, n in zip(prods, c):
            if n: x, k = promo_price(p['price'], p.get('promo'), n); price += x; known &= k
        red = any(n and covers(prods, tuple(m - (i == j) for j, m in enumerate(c)), need, base) for i, n in enumerate(c))
        promo = any(n and p.get('promo') for p, n in zip(prods, c))
        if red and not promo: continue
        amount = sum(p['amount'] * n for p, n in zip(prods, c)); left = amount - tot
        big = max((p['amount'] for p, n in zip(prods, c) if n), default=0); sealed = math.floor(left / big + 1e-9) * big if sum(c) > 1 else 0
        opts.append({'packs': {p['id']: n for p, n in zip(prods, c) if n}, 'price': round(price, 2), 'amount': amount, 'left': round(left, 2), 'sealed': sealed, 'promo_unclear': not known})
    if not opts: return None, None, 'geen passend product'
    opts.sort(key=lambda o: (o['price'], o['left'], sum(o['packs'].values()))); b = opts[0]; R = s.rules
    rate = s.history.get('families', {}).get(f, {}).get('per_day')
    cap = pref.get('max_stock')
    def usable(o, optimistic=False):
        op = o['left'] - o['sealed']
        if optimistic: u = o['left']
        elif fam.get('nonfood') and not rate: u = o['left']
        elif o['left'] == 0: return 0
        elif rate is None: return None
        else: u = min(op, rate * keep_days(s, fam, True)) + min(o['sealed'], rate * keep_days(s, fam, False))
        return min(u, cap) if cap is not None else u
    # Klim trap voor trap omhoog: vergelijk een grotere keuze steeds met de beste kleinere, zodat 4,5 kg rijst
    # tegen 1 kg wordt afgewogen en niet tegen het duurste kleine pakje.
    best, gain, ask, wants_freezer = b, 0, None, False
    frz = s.prefs.get('freeze_leftovers'); days = keep_days(s, fam, True)
    if cap is not None: opts = [o for o in opts if o is b or o['left'] <= cap + 1e-6]
    def step(o, cur, uo, uc):
        net = (uo - uc) * cur['price'] / cur['amount'] - (o['price'] - cur['price'])
        waste = o['left'] - uo
        return net, net >= R['min_saving_eur'] and net >= o['price'] * R['min_saving_pct'] / 100 and waste <= o['amount'] * R['max_waste_pct'] / 100
    for o in sorted((o for o in opts if o['amount'] > b['amount'] + 1e-6), key=lambda o: (o['amount'], o['price'])):
        extra = o['price'] - best['price']; uo, uc = usable(o), usable(best)
        if uo is not None and uc is not None:                       # verbruik bekend: gewoon uitrekenen
            n, good = step(o, best, uo, uc)
            if good: best, gain = o, gain + n
            continue
        n, good = step(o, best, o['left'], best['left']); ratio = o['left'] / tot
        if days < R['long_open_days']:
            if good and fam.get('freezable') and frz is None and ratio <= R['auto_ratio']: wants_freezer = True
            continue
        cheap = extra <= R['cheap_upgrade_eur'] and n > 0 and fam['opened_days'] >= R['long_open_days']
        if ratio <= R['auto_ratio'] and (cheap or (good and (days >= R['pantry_days'] or fam['opened_days'] < R['long_open_days']))): best, gain = o, gain + n; ask = None
        elif good and ratio <= R['ask_ratio'] and ask is None: ask = {'option': o, 'saving': round(n, 2)}
    if wants_freezer: ask = ask or {'option': None, 'saving': 0, 'freezer': True}
    if fam.get('nonfood') and best is not b and cap is None and f'{f}:opslag' not in s.prefs.get('answers', {}): ask = {'option': best, 'saving': round(gain, 2), 'storage': True}
    why = 'goedkoopste dat genoeg is' if best is b else f'groter is netto circa €{gain:.2f} voordeliger en de rest blijft lang genoeg goed'
    return best, ask, why

def evidence(s, f, need):
    """Wat de aankopen zeggen over voorraad die niet is vastgelegd: laatste aankoop die nog goed is, en wat er nog geleverd wordt."""
    fam = s.products[f]; out = {}; inc = {}
    for r in s.history.get('incoming', []):
        if r['date'] >= str(TODAY) and s.by_id.get(r['id'], ('',))[0] == f: inc[r['date']] = inc.get(r['date'], 0) + r['qty'] * s.by_id[r['id']][1]['amount']
    if inc: d = min(inc); out['incoming'] = {'date': d, 'amount': inc[d]}
    if any(x['family'] == f for x in s.prefs.get('stock', [])) or fam.get('nonfood'): return out
    buys = {}
    for i, p in s.history.get('products', {}).items():
        if s.by_id.get(i, ('',))[0] == f:
            for b in p['buys']: buys[b['date']] = buys.get(b['date'], 0) + b['qty'] * s.by_id[i][1]['amount']
    if buys:
        d = max(buys); age = (TODAY - dt.date.fromisoformat(d)).days; rate = s.history.get('families', {}).get(f, {}).get('per_day')
        left = buys[d] - (rate or 0) * age
        if age <= max(fam['opened_days'], fam['sealed_days']) and left > 0:
            sure = fam['opened_days'] >= s.rules['pantry_days'] and left >= 3 * need and age <= 180
            out['bought_before'] = {'date': d, 'amount': buys[d], 'days_ago': age, 'verdict': 'vrijwel zeker in huis' if sure else 'navragen'}
    return out
def cmd_plan(s, a):
    cart = {k: int(v) for k, v in (load(a.cart, {}) if a.cart else {}).items()}
    placed = s.list.get('placed', {}); manual = {k: max(0, v - placed.get(k, 0)) for k, v in cart.items()}; manual = {k: v for k, v in manual.items() if v}
    ordered = bool(a.cart and placed and not cart)
    removed = {} if ordered or not a.cart else {i: n - cart.get(i, 0) for i, n in placed.items() if cart.get(i, 0) < n}
    removed_f = {s.by_id[i][0] for i in removed if i in s.by_id}
    need, src, probs, spices = {}, {}, [], {}
    for d in s.list['dishes']:
        r = s.recipes.get(d['recipe'])
        if not r: probs.append(f"recept ontbreekt: {d['recipe']}"); continue
        for n in r['needs']:
            if n['product'] not in s.by_id: probs.append(f"product {n['product']} ({n['name']}) uit {d['recipe']} staat niet in products.json"); continue
            f, p = s.by_id[n['product']]; fam = s.products[f]; v = to_family(fam, (n['amount'] or 0) * d['times'], n['unit'])
            if v is None: probs.append(f"kan {n['text']} niet omrekenen naar {fam['unit']} voor {f}"); continue
            var = p.get('variant', fam.get('base_variant', 'gewoon')); need.setdefault(f, {}); need[f][var] = need[f].get(var, 0) + v
            src.setdefault(f, []).append({'dish': r['title'], 'amount': v})
        for sp in r['spices']: spices[sp['name']] = spices.get(sp['name'], 0) + sp['grams'] * d['times']
        for x in r['from_stock']: spices.setdefault(re.sub(r'^(?:eet|thee)lepels? ', '', num(x)[1] if num(x)[0] is not None else x).capitalize(), 0)
    for f, v in s.list.get('loose', {}).items():
        b = s.products[f].get('base_variant', 'gewoon'); need.setdefault(f, {}); need[f][b] = need[f].get(b, 0) + v; src.setdefault(f, []).append({'dish': 'los', 'amount': v})
    lines, target, qs, total = [], {}, [], 0
    ans = s.prefs.get('answers', {})
    for f, nd in need.items():
        fam = s.products[f]; tot = sum(nd.values()); have = stock_for(s, f)
        mine = sum(s.by_id[i][1]['amount'] * n for i, n in manual.items() if i in s.by_id and s.by_id[i][0] == f)
        line = {'family': f, 'need': round(tot, 2), 'unit': fam['unit'], 'for': src[f], **evidence(s, f, tot)}
        if have: line['in_stock'] = have
        if mine: line['already_in_cart_by_user'] = mine
        if f in s.list.get('not_needed', []): line['skip'] = 'al in huis volgens gebruiker'; lines.append(line); continue
        if f in removed_f: line['skip'] = 'door gebruiker uit het mandje gehaald'; lines.append(line); continue
        rest = have + mine; nd2 = {}
        for v, q in sorted(nd.items(), key=lambda x: x[0] == fam.get('base_variant', 'gewoon')):
            t = min(rest, q); rest -= t
            if q - t > 1e-6: nd2[v] = q - t
        if not nd2: line['skip'] = 'genoeg in huis of al in mandje'; lines.append(line); continue
        best, ask, why = choose(s, f, fam, nd2)
        if not best: probs.append(f'{f}: {why}'); lines.append(line); continue
        if ask and ask.get('freezer'):
            if not any(q['key'] == 'freeze_leftovers' for q in qs): qs.append({'key': 'freeze_leftovers', 'families': [f]})
            else: next(q for q in qs if q['key'] == 'freeze_leftovers')['families'].append(f)
            ask = None
        key = f"{f}:{'opslag' if ask and ask.get('storage') else 'groter'}"
        if ask and ans.get(key, {}).get('value') is True: best, why, ask = ask['option'], 'grotere verpakking volgens eerder antwoord', None
        elif ask and key in ans: ask = None
        line.update(buy=[{'id': i, 'name': s.by_id[i][1]['name'], 'size': s.by_id[i][1]['size'], 'n': n, 'price': s.by_id[i][1]['price'], 'promo': s.by_id[i][1].get('promo')} for i, n in best['packs'].items()],
                    price=best['price'], left=best['left'], why=why)
        if best['promo_unclear']: line['promo_unclear'] = True
        for i, n in best['packs'].items(): target[i] = target.get(i, 0) + n
        total += best['price']; lines.append(line)
        if ask:
            o = ask['option']; qs.append({'key': key, 'family': f, 'now': line['buy'], 'now_price': best['price'], 'bigger': [{'id': i, 'name': s.by_id[i][1]['name'], 'size': s.by_id[i][1]['size'], 'n': n} for i, n in o['packs'].items()],
                                         'bigger_price': o['price'], 'bigger_left': o['left'], 'unit': fam['unit'], 'saving': ask['saving'], 'keeps_days_opened': keep_days(s, fam, True), 'freezable': bool(fam.get('freezable')), 'storage': bool(ask.get('storage'))})
    known = {x.lower() for x in s.prefs.get('always_in_stock', [])}; miss = {k: v for k, v in spices.items() if k.lower() not in known}
    changes = []
    for i in sorted(set(target) | set(placed)):
        if i in removed: continue
        want = target.get(i, 0) + manual.get(i, 0); now = cart.get(i, 0) if a.cart else placed.get(i, 0)
        if want != now: changes.append({'id': i, 'name': s.by_id[i][1]['name'] if i in s.by_id else i, 'from': now, 'to': want})
    old = sorted({f for f in need if any(p.get('checked', '') < str(TODAY) for p in s.products[f]['products'])})
    return {'dishes': s.list['dishes'], 'lines': lines, 'total': round(total, 2), 'cart_changes': changes, 'questions': qs, 'pantry_unknown': {k: round(v, 1) for k, v in miss.items()},
            'problems': probs, 'prices_not_from_today': {f: s.products[f].get('query') for f in old}, 'user_items_in_cart': manual, 'removed_by_user': removed, 'probably_ordered': ordered}

def cmd_placed(s, a):
    """before = mandje voor de wijzigingen, after = mandje erna. Wat er al extra lag blijft van de gebruiker."""
    rd = lambda f: {k: int(v) for k, v in load(f, {}).items()}
    before, after = rd(a.before), rd(a.after); old = s.list.get('placed', {})
    p = cmd_plan(s, argparse.Namespace(cart=a.before)); manual = p['user_items_in_cart']
    s.list['placed'] = {i: n - manual.get(i, 0) for i, n in after.items() if n - manual.get(i, 0) > 0 and (i in old or any(c['id'] == i for c in p['cart_changes']))}
    s.put('list')
    return {'placed': s.list['placed'], 'not_done': [{**c, 'now': after.get(c['id'], 0)} for c in p['cart_changes'] if after.get(c['id'], 0) != c['to']]}
def cmd_stock(s, a):
    """Zet wat er in huis is. 0 = op."""
    fam = s.products[a.family]; st = s.prefs.setdefault('stock', []); st[:] = [x for x in st if x['family'] != a.family]
    if a.amount > 0: st.append({'family': a.family, 'amount': a.amount, 'unit': fam['unit'], 'since': str(TODAY), 'until': a.until or str(TODAY + dt.timedelta(days=keep_days(s, fam, True))), 'source': 'gebruiker'})
    s.put('preferences'); return {'stock': st}
def cmd_answer(s, a):
    """Leg een antwoord vast. Sleutels: freeze_leftovers, channel, always_in_stock, not_needed, rules.X, families.F.avoid|only|max_stock, of een vraagsleutel uit plan."""
    v = json.loads(a.value); k = a.key; log = {'value': v, 'date': str(TODAY), 'source': a.source}
    if a.note: log['note'] = a.note
    if k in ('freeze_leftovers', 'channel'): s.prefs[k] = v
    elif k == 'always_in_stock': s.prefs['always_in_stock'] = sorted(set(s.prefs.get(k, [])) | set(v)); log = None
    elif k == 'not_needed': s.list['not_needed'] = sorted(set(s.list.get(k, [])) | set(v)); log = None
    elif k.startswith('rules.'):
        n = k[6:]
        if n not in DEFAULT_RULES: return {'error': f'onbekende regel {n}', 'rules': DEFAULT_RULES}
        s.prefs.setdefault('rules', {})[n] = v
    elif k.startswith('families.'):
        f, n = k[9:].rsplit('.', 1)
        if f not in s.products or n not in ('avoid', 'only', 'max_stock'): return {'error': f'onbekend: {k}'}
        s.prefs.setdefault('families', {}).setdefault(f, {})[n] = v
    if log: s.prefs.setdefault('answers', {})[k] = log
    s.put('preferences', 'list'); return {'saved': k, 'value': v}
def cmd_family(s, a):
    """Voeg families toe of vul ze aan: {"naam": {query, unit, sealed_days, opened_days, freezable, convert?, nonfood?, base_variant?, products:[{id,name,size,amount,price,variant?}], other:[...]}}"""
    new = load(a.file, {}); err = []
    for f, fam in new.items():
        old = s.products.get(f); m = {**(old or {}), **fam}
        for k in ('query', 'unit', 'sealed_days', 'opened_days', 'products'):
            if k not in m: err.append(f'{f}: {k} ontbreekt')
        if old:
            for k in ('products', 'other'):
                ids = {p['id'] for p in fam.get(k, [])}; m[k] = [p for p in old.get(k, []) if p['id'] not in ids] + fam.get(k, [])
            pid = {p['id'] for p in m['products']}; m['other'] = [p for p in m['other'] if p['id'] not in pid]
        for p in m.get('products', []):
            if not re.match(r'^wi\d+$', p.get('id', '')) or not p.get('amount') or p.get('price') is None: err.append(f"{f}: product onvolledig {p.get('id')}")
            o = s.by_id.get(p.get('id'))
            if o and o[0] != f: err.append(f"{p['id']} zit al in {o[0]}")
            p.setdefault('size', ''); p.setdefault('checked', str(TODAY))
        m.setdefault('freezable', False); new[f] = m
    if err: return {'error': err}
    s.products.update(new); s.put('products'); return {'saved': sorted(new), 'families': len(s.products)}
def cmd_close(s, a):
    p = cmd_plan(s, argparse.Namespace(cart=None)); kept = []
    use = {l['family']: l for l in p['lines']}
    for f, l in use.items():
        fam = s.products[f]; have = stock_for(s, f); used = min(have, l['need']); old = [x for x in s.prefs.get('stock', []) if x['family'] == f]
        left = l['left'] if 'left' in l else have - used
        if fam.get('nonfood') or all(x['dish'] == 'los' for x in l['for']) or l.get('skip', '').startswith(('al in huis', 'door')): continue
        if left < .1 * min(x['amount'] for x in fam['products']): left = 0
        if left > 0 and fam['opened_days'] >= s.rules['long_open_days'] or left > 0 and fam.get('freezable') and s.prefs.get('freeze_leftovers') is True:
            s.prefs['stock'] = [x for x in s.prefs.get('stock', []) if x['family'] != f]
            until = TODAY + dt.timedelta(days=min(3650, keep_days(s, fam, True))); e = {'family': f, 'amount': left, 'unit': fam['unit'], 'since': str(TODAY), 'until': str(until), 'source': 'berekend'}
            s.prefs['stock'].append(e); kept.append(e)
        elif old: s.prefs['stock'] = [x for x in s.prefs['stock'] if x['family'] != f]
    done = s.list['dishes']; s.list = {'dishes': [], 'loose': {}, 'placed': {}, 'not_needed': [], 'last_closed': {'date': str(TODAY), 'dishes': [d['recipe'] for d in done]}}
    s.put('list', 'preferences'); return {'closed': done, 'kept_as_stock': kept}

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True)
    for n in ('recipes', 'add', 'remove', 'loose', 'refresh', 'plan', 'placed', 'stock', 'answer', 'family', 'close'):
        p = sub.add_parser(n); p.add_argument('--cooking', required=True)
        if n in ('add', 'remove'): p.add_argument('items', nargs='+')
        if n == 'loose': p.add_argument('family'); p.add_argument('amount', type=float)
        if n in ('refresh', 'family'): p.add_argument('file')
        if n == 'placed': p.add_argument('before'); p.add_argument('after')
        if n == 'stock': p.add_argument('family'); p.add_argument('amount', type=float); p.add_argument('--until')
        if n == 'answer': p.add_argument('key'); p.add_argument('value'); p.add_argument('--note'); p.add_argument('--source', default='gebruiker')
        if n == 'plan': p.add_argument('--cart')
    a = ap.parse_args(); s = Store(a.cooking)
    json.dump(globals()['cmd_' + a.cmd](s, a), sys.stdout, ensure_ascii=False, indent=1); print()
if __name__ == '__main__': main()
