#!/usr/bin/env python3
"""Rekenkern van `groceries-analysis`: verwerkt aankopen tot history.json.

  analyse.py merge  --cooking DIR aankopen.json   voeg aankopen toe (dubbele regels tellen niet opnieuw)
  analyse.py report --cooking DIR                 cijfers per familie, plus producten die nog geen familie hebben

aankopen.json: [{"order": "uniek kenmerk of datum", "date": "JJJJ-MM-DD", "id": "wi123", "name": "...", "size": "500 gram",
                 "qty": 1, "price": 1.99 of null, "channel": "online"|"winkel"|null}]
Regels met een datum in de toekomst zijn een openstaande bestelling; die komen in `incoming`.
"""
import argparse, datetime as dt, json, os, sys
from collections import Counter
TODAY = dt.date.today()
def load(p, d):
    try: return json.load(open(p, encoding='utf-8'))
    except FileNotFoundError: return d
def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    for n in ('merge', 'report'):
        p = sub.add_parser(n); p.add_argument('--cooking', required=True); p.add_argument('--months', type=int, default=12)
        if n == 'merge': p.add_argument('file')
    a = ap.parse_args(); d = os.path.join(a.cooking, '_Groceries'); hp = os.path.join(d, 'history.json')
    h = load(hp, {}); h.setdefault('products', {}); prods = load(os.path.join(d, 'products.json'), {}); added = skipped = 0
    cut = str(TODAY - dt.timedelta(days=int(a.months * 30.5)))
    if a.cmd == 'merge':
        rows = load(a.file, []); future = [r for r in rows if r['date'] > str(TODAY)]
        # een bestelling die nog moet komen telt niet als verbruik, maar groceries moet hem wel zien
        h['incoming'] = [{'date': r['date'], 'id': r['id'], 'name': r['name'], 'size': r.get('size'), 'qty': r['qty']} for r in future]
        for r in rows:
            if r['date'] > str(TODAY): continue
            if r['date'] < cut: skipped += 1; continue
            p = h['products'].setdefault(r['id'], {'name': r['name'], 'size': r.get('size'), 'buys': []}); p.update(name=r['name'], size=r.get('size') or p.get('size'))
            if any(b['order'] == r['order'] for b in p['buys']): skipped += 1; continue
            p['buys'].append({'order': r['order'], 'date': r['date'], 'qty': r['qty'], 'price': r.get('price'), 'channel': r.get('channel')}); added += 1
    for p in h['products'].values(): p['buys'] = sorted((b for b in p['buys'] if b['date'] >= cut), key=lambda b: b['date'])
    h['products'] = {k: p for k, p in h['products'].items() if p['buys']}
    fam_of = {x['id']: (f, x) for f, fam in prods.items() for x in fam['products'] + fam.get('other', [])}; fams = {}; loose = []
    for i, p in h['products'].items():
        if i in fam_of:
            f, x = fam_of[i]; e = fams.setdefault(f, {'buys': [], 'mix': Counter()}); n = sum(b['qty'] for b in p['buys'])
            e['buys'] += [(b['date'], b['qty'] * x['amount']) for b in p['buys']]; e['mix'][i] += n
        else: loose.append({'id': i, 'name': p['name'], 'size': p['size'], 'times': len(p['buys']), 'qty': sum(b['qty'] for b in p['buys']), 'last': p['buys'][-1]['date']})
    out = {}
    for f, e in fams.items():
        days = sorted({b[0] for b in e['buys']}); tot = sum(b[1] for b in e['buys']); span = (dt.date.fromisoformat(days[-1]) - dt.date.fromisoformat(days[0])).days
        # verbruik = alles behalve de laatste aankoop, gedeeld door de tijd tot die laatste aankoop. Onder 3 aankoopdagen is dat gokken.
        rate = (tot - sum(b[1] for b in e['buys'] if b[0] == days[-1])) / span if len(days) >= 3 and span >= 14 else None
        out[f] = {'per_day': round(rate, 3) if rate else None, 'unit': prods[f]['unit'], 'times': len(days), 'interval_days': round(span / (len(days) - 1)) if len(days) > 1 else None, 'last': days[-1],
                  'mix': [{'id': i, 'name': h['products'][i]['name'], 'size': h['products'][i]['size'], 'qty': n} for i, n in e['mix'].most_common()]}
    h['families'] = out; h['updated'] = str(TODAY); h['months'] = a.months
    ch = Counter(b.get('channel') for p in h['products'].values() for b in p['buys']); h['channels'] = {str(k): v for k, v in ch.items()}
    tmp = hp + '.tmp'; json.dump(h, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, hp)
    json.dump({'added': added, 'skipped': skipped, 'channels': h['channels'], 'families': out, 'without_family': sorted(loose, key=lambda x: -x['times'])}, sys.stdout, ensure_ascii=False, indent=1); print()
if __name__ == '__main__': main()
