#!/usr/bin/env python3
"""Maakt recept-PDF's in Cooking/<Categorie>/ in de opmaak die `groceries` kan inlezen.

  recipe_pdf.py categories --cooking DIR                 bestaande categorieën met hun recepten
  recipe_pdf.py make  --cooking DIR recept.json          maak de PDF
         [--replace]                                     een bestaande PDF met dezelfde naam vervangen
         [--new-category]                                de map van een nieuwe categorie aanmaken
  recipe_pdf.py show  bestand.pdf                        het recept als recept.json, om aan te passen

De PDF is de enige bron. Het recept zit ook als bijlage recept.json in de PDF, zodat `show` het kan teruglezen.
Rekent de kosten uit. Daarna `recipes` van groceries draaien. Formaat: references/formats.md.
Nodig: reportlab en pypdf.
"""
import argparse, html, io, json, os, re, sys

FRAC = {'½': .5, '¼': .25, '¾': .75, '⅓': 1 / 3, '⅔': 2 / 3}
UNIT = {'gram': 'g', 'kilogram': 'kg', 'milliliter': 'ml', 'liter': 'l', 'stuk': 'stuks', 'per': 'stuks'}
MONTHS = 'januari februari maart april mei juni juli augustus september oktober november december'.split()
RED, INK, CREAM, LINE, SOFT = '#8f2d14', '#26211d', '#fbf1e6', '#e4d8cb', '#d9a892'

class Fout(Exception): pass

def qty(t):
    """'450 g, 10 plakjes' -> (450,'g'); 'per stuk' -> (1,'stuks'). Gewicht gaat voor aantal, net als in groceries."""
    best = None
    if t.strip() == 'per stuk': return 1.0, 'stuks'
    for part in re.split(r',\s+', t.strip()):
        m = re.match(r'^(\d+(?:[.,]\d+)?)?\s*([½¼¾⅓⅔])?\s*([a-zA-Z]*)', part)
        if not (m[1] or m[2]): continue
        v = float((m[1] or '0').replace(',', '.')) + FRAC.get(m[2], 0); u = UNIT.get(m[3].lower(), m[3].lower())
        if u in ('kg', 'l'): v, u = v * 1000, {'kg': 'g', 'l': 'ml'}[u]
        if u not in ('g', 'ml'): u = 'stuks'
        if best is None or (u != 'stuks' and best[1] == 'stuks'): best = (v, u)
    return best
def nl(v): return f'{round(v, 2):g}'.replace('.', ',')
def euro(v): return f'€{v:.2f}'.replace('.', ',')

def costs(r):
    """Vult per ingrediënt `_price` (aan de kassa), `_used` (wat je gebruikt) en `_left` in."""
    for i in r['ingredients']:
        for k in ('id', 'name', 'pack', 'need', 'price'):
            if i.get(k) in (None, ''): raise Fout(f"{i.get('name') or i.get('id')}: {k} ontbreekt")
        if not re.match(r'^wi\d+$', i['id']): raise Fout(f"{i['name']}: alleen producten van ah.nl (wi123) in de tabel; zet iets anders in `stock`")
        n = i.get('packs', 1); p, q = qty(i['pack']), qty(i['need'])
        if not q: raise Fout(f"{i['name']}: hoeveelheid {i['need']!r} niet te lezen")
        i['_price'] = i['price'] * n
        if p and p[1] == q[1]:
            rest = p[0] * n - q[0]
            if rest < -.01: raise Fout(f"{i['name']}: {i['need']} nodig, maar {n}x {i['pack']} is te weinig; pas packs aan")
            if n > 1 and rest >= p[0] - .01: raise Fout(f"{i['name']}: {n}x {i['pack']} is meer dan nodig voor {i['need']}")
            share = q[0] / (p[0] * n); left = 'niets' if rest < .01 else f"{nl(rest)} {'stuk' if p[1] == 'stuks' and rest <= 1 else p[1]}"
        elif i.get('share') is not None: share, left = i['share'], None
        else: raise Fout(f"{i['name']}: {i['pack']} en {i['need']} hebben een andere eenheid; geef share (gebruikt deel van de aankoop, 0 tot 1) en left")
        i['_used'] = i['_price'] * share
        i['_left'] = i.get('left') or (left + (f", {i['left_note']}" if i.get('left_note') and left != 'niets' else '') if left else None)
        if not i['_left']: raise Fout(f"{i['name']}: left ontbreekt")
    return sum(i['_used'] for i in r['ingredients']), sum(i['_price'] for i in r['ingredients'])

def validate(r):
    for k in ('title', 'category', 'portions', 'intro', 'ingredients', 'sections'):
        if not r.get(k): raise Fout(f'{k} ontbreekt')
    if not isinstance(r['portions'], int) or r['portions'] < 1: raise Fout('portions moet een geheel getal zijn; wat je in één keer neemt is 1 portie')
    if re.search(r'[/\\:]|^[_.]', r['category'] + '|' + r['title']) or r['title'][0] in '_.': raise Fout('titel of categorie bevat tekens die niet in een bestandsnaam kunnen')
    if not r.get('prices_from'): raise Fout('prices_from ontbreekt (datum van de prijzen, JJJJ-MM-DD)')
    for s in r.get('spices', []):
        if not re.search(r'(lepels?|snuf\w*)$', s.get('amount', '')) or s.get('grams') is None or not s.get('step'): raise Fout(f"kruid {s.get('name')}: amount in lepels of snufjes, grams en step zijn nodig")
    for t in [i.get('need', '') for i in r['ingredients']] + [i.get('pack', '') for i in r['ingredients']] + r.get('stock', []):
        if re.search('[⅓⅔]', t): raise Fout(f'{t!r}: derden zijn niet terug te lezen; gebruik gram of ml')
    for s in r.get('stock', []):
        if ',' in s or ' en ' in s: raise Fout(f'stock {s!r}: één product per regel, zonder komma')

def build(r):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.lib.pagesizes import A5
    from reportlab.lib.styles import ParagraphStyle as PS
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, ListFlowable, ListItem, PageTemplate, Paragraph, Spacer, Table, TableStyle
    a = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
    for n in ('Regular', 'SemiBold', 'Bold'): pdfmetrics.registerFont(TTFont('SS3-' + n, os.path.join(a, f'SourceSans3-{n}.ttf')))
    ink, red = HexColor(INK), HexColor(RED); W = A5[0] - 24 * mm
    body = PS('b', fontName='SS3-Regular', fontSize=11.5, leading=15.5, textColor=ink, spaceAfter=2 * mm, allowWidows=0, allowOrphans=0)
    meta = PS('m', body, spaceAfter=0); cell = PS('c', body, fontSize=10, leading=13.5, spaceAfter=0); right = PS('r', cell, alignment=TA_RIGHT)
    head = PS('h', cell, fontName='SS3-SemiBold'); headr = PS('hr', head, alignment=TA_RIGHT)
    h1 = PS('h1', body, fontName='SS3-Bold', fontSize=23, leading=26, textColor=red, spaceAfter=3 * mm)
    h2 = PS('h2', body, fontName='SS3-SemiBold', fontSize=14, leading=18, textColor=red, spaceBefore=4.5 * mm, spaceAfter=1.5 * mm, keepWithNext=1)
    def rich(t):
        """Tekst met markdown-links: [naam](https://...) of [ander recept](Ander Recept.pdf)."""
        t = html.escape(t, quote=False).replace('⅓', '1/3').replace('⅔', '2/3')     # ontbreken in het lettertype
        t = re.sub(r'(\d|[½¼¾⅓⅔]) (g|kg|ml|l|cm|mm|°C|minuten|minuut|uur|stuks|stuk)\b', '\\1\u00a0\\2', t)
        link = lambda m: f'<a href="{m[2] if re.match("https?:", m[2]) else "pdf:" + m[2]}" color="{RED}"><u color="{SOFT}">{m[1]}</u></a>'
        return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, t)
    P = lambda t, st=body: Paragraph(rich(t), st)
    def table(rows, widths, extra=()):
        t = Table(rows, colWidths=[W * w for w in widths], repeatRows=1, hAlign='LEFT')
        t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-2, -1), 2 * mm), ('RIGHTPADDING', (-1, 0), (-1, -1), 0),
                               ('TOPPADDING', (0, 0), (-1, -1), 1 * mm), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5 * mm), ('LINEBELOW', (0, 0), (-1, 0), .4 * mm, red), ('LINEBELOW', (0, 1), (-1, -1), .2 * mm, HexColor(LINE)), *extra]))
        return t
    used, till = costs(r); n = r['portions']; over = any(i['_left'] != 'niets' for i in r['ingredients'])
    money = f"De ingrediënten die je gebruikt kosten {euro(used)}" + (f" in totaal en {euro(used / n)} per portie." if n > 1 else '.')
    if over: money += f" Aan de kassa betaal je {euro(till)}, omdat je van een of meer producten iets overhoudt."
    box = Table([[[P(f"Voor {n} portie{'s' if n > 1 else ''}, {r['intro']}", meta), Spacer(1, 1.5 * mm), P(money, meta)]]], colWidths=[W])
    box.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), HexColor(CREAM)), ('ROUNDEDCORNERS', [2 * mm] * 4), ('LEFTPADDING', (0, 0), (-1, -1), 4 * mm), ('RIGHTPADDING', (0, 0), (-1, -1), 4 * mm), ('TOPPADDING', (0, 0), (-1, -1), 2.5 * mm), ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5 * mm)]))
    story = [P(r['title'], h1), box, P('Boodschappen', h2)]
    rows = [[P('Product', head), P('Verpakking', head), P('Nodig', head), P('Prijs', headr), P('Over', head)]]
    for i in r['ingredients']:
        k = i.get('packs', 1)
        rows.append([P(f"[{i['name']}](https://www.ah.nl/producten/product/{i['id']})" + (f", {i['note']}" if i.get('note') else ''), cell),
                     P((f'{k}x ' if k > 1 else '') + i['pack'], cell), P(i['need'] + (', geschat' if i.get('est') else ''), cell), P(euro(i['_price']), right), P(i['_left'], cell)])
    story += [table(rows, (.33, .18, .16, .13, .20)), Spacer(1, 2.5 * mm)]
    y, m, d = map(int, r['prices_from'].split('-')); extra = ' Kruiden en producten uit de voorraad zijn niet meegerekend.' if r.get('spices') or r.get('stock') else ''
    story.append(P(f'De prijzen komen van ah.nl op {d} {MONTHS[m - 1]} {y}.{extra}'))
    if r.get('stock'): story.append(P('Uit de voorraad: ' + ', '.join(r['stock']) + '.'))
    story += [P(t) for t in r.get('notes', [])]
    if r.get('spices'):
        rows = [[P('Kruid', head), P('Hoeveelheid', head), P('Gewicht', head), P('Stap', headr)]] + [[P(s['name'], cell), P(s['amount'], cell), P(f"{nl(s['grams'])} g", cell), P(str(s['step']), right)] for s in r['spices']]
        story.append(KeepTogether([P('Kruiden', h2), table(rows, (.42, .29, .16, .13)), Spacer(1, 2.5 * mm)] + [P(t) for t in r.get('spice_notes', [])]))
    for s in r['sections']:
        part = [P(s['title'], h2)] + [P(t) for t in s.get('text', [])]
        if s.get('steps'):
            part.append(ListFlowable([ListItem(P(t, PS('li', body, spaceAfter=1.4 * mm)), bulletColor=red) for t in s['steps']], bulletType='1', bulletFormat='%s.', bulletFontName='SS3-Bold', bulletFontSize=11.5, leftIndent=7 * mm, bulletDedent=5.2 * mm))
        if s.get('bullets'):
            part.append(ListFlowable([ListItem(P(t, PS('li', body, spaceAfter=1.4 * mm)), bulletColor=ink) for t in s['bullets']], bulletType='bullet', start='•', bulletFontName='SS3-Regular', bulletFontSize=11.5, leftIndent=7 * mm, bulletDedent=4 * mm))
        story.append(KeepTogether(part + [P(t) for t in s.get('after', [])]))

    class Numbered(Canvas):
        def __init__(c, *x, **k): Canvas.__init__(c, *x, **k); c.pages = []
        def showPage(c): c.pages.append(dict(c.__dict__)); c._startPage()
        def save(c):
            for k, st in enumerate(c.pages, 1):
                c.__dict__.update(st); c.setFont('SS3-Regular', 7.5); c.setFillColor(ink)
                c.drawString(12 * mm, 7 * mm, r['title']); c.drawRightString(A5[0] - 12 * mm, 7 * mm, f'{k} / {len(c.pages)}'); Canvas.showPage(c)
            Canvas.save(c)
    buf = io.BytesIO(); doc = BaseDocTemplate(buf, pagesize=A5, title=r['title'], author='', lang='nl')
    doc.addPageTemplates(PageTemplate(frames=[Frame(12 * mm, 14 * mm, W, A5[1] - 26 * mm, 0, 0, 0, 0)])); doc.build(story, canvasmaker=Numbered)
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(buf.getvalue())))
    clean = {**r, 'ingredients': [{k: v for k, v in i.items() if not k.startswith('_')} for i in r['ingredients']]}
    w.add_attachment('recept.json', json.dumps(clean, ensure_ascii=False, indent=1).encode()); out = io.BytesIO(); w.write(out)
    return out.getvalue(), len(w.pages), used, till

def categories(cooking):
    return {d: sorted(f[:-4] for f in os.listdir(os.path.join(cooking, d)) if f.lower().endswith('.pdf')) for d in sorted(os.listdir(cooking)) if not d.startswith(('_', '.')) and os.path.isdir(os.path.join(cooking, d))}

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('categories'); p.add_argument('--cooking', required=True)
    p = sub.add_parser('make'); p.add_argument('--cooking', required=True); p.add_argument('file'); p.add_argument('--replace', action='store_true'); p.add_argument('--new-category', action='store_true')
    sub.add_parser('show').add_argument('file'); a = ap.parse_args(); code = 0
    try:
        if a.cmd == 'categories': out = categories(a.cooking)
        elif a.cmd == 'show':
            from pypdf import PdfReader
            x = PdfReader(a.file).attachments.get('recept.json')
            if not x: raise Fout('geen recept.json in deze PDF (met de hand of door een oudere versie gemaakt); lees de tekst en schrijf recept.json opnieuw')
            out = json.loads(x[0])
        else:
            with open(a.file, encoding='utf-8') as f: r = json.load(f)
            validate(r); d = os.path.join(a.cooking, r['category']); have = categories(a.cooking)
            if r['category'] not in have and not a.new_category: raise Fout(f"categorie {r['category']!r} bestaat nog niet (wel: {', '.join(have) or 'geen'}); vraag eerst, daarna --new-category")
            same = [f'{c}/{t}.pdf' for c, ts in have.items() for t in ts if t.lower() == r['title'].lower()]; path = os.path.join(d, r['title'] + '.pdf')
            if same and not (a.replace and same == [f"{r['category']}/{r['title']}.pdf"]): raise Fout(f'{same[0]} bestaat al; gebruik --replace met dezelfde titel en categorie om aan te passen')
            data, pages, used, till = build(r); os.makedirs(d, exist_ok=True)
            with open(path + '.tmp', 'wb') as f: f.write(data)
            os.replace(path + '.tmp', path)
            out = {'written': f"{r['category']}/{r['title']}.pdf", 'pages': pages, 'cost_used': round(used, 2), 'cost_checkout': round(till, 2), 'next': 'draai recipes van groceries'}
    except Fout as e: out, code = {'error': str(e)}, 1
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1); print(); sys.exit(code)
if __name__ == '__main__': main()
