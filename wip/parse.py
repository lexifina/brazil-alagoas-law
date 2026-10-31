"""Alagoas: the Constituição do Estado de Alagoas as compiled by the Assembleia Legislativa -> corpus.d/10-constituicao.json.
Reads only .cache/. Private (never published).

    python -X utf8 parse.py --today 2026-10-30

The Assembly's compiled edition (PDF from its SAPL, "constituicao_de_alagoas_ate_emenda_52.pdf") prints the text in
force in body type and every superseded wording ("REDAÇÃO ORIGINAL: ...") and editorial note ("NOTA: ...") in small grey
italics; alread.py keeps only the body type. The Emendas Constitucionais printed after the text (from page 173) are
not part of it; the last one's own date ("SALA DAS SESSÕES ..., em Maceió, <date>") dates the version.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import alread  # noqa: E402
from br_lib import units_of, write_part, sha, MONTHS, LONG, HEAD  # noqa: E402

CACHE = HERE / '.cache'
CON_URL = 'https://sapl.al.al.leg.br/media/sapl/public/normajuridica/1989/2/constituicao_de_alagoas_ate_emenda_52.pdf'
CON_PAGE = 'https://www.al.al.leg.br/leis/constituicao-estadual'
FIRST, LAST = 14, 171  # 0-based pages: TÍTULO I .. the last ADCT article; page 172 is the divider "EMENDAS À CONSTITUIÇÃO"
SITE = 'https://www.al.al.leg.br'
LIC = ('Texts: Assembleia Legislativa do Estado de Alagoas (www.al.al.leg.br, SAPL sapl.al.al.leg.br). Lei 9.610/1998 '
       'art. 8 IV: the texts of laws and other official acts are not protected by copyright. Non-official text: only '
       'the Diário Oficial do Estado is authoritative.')
COUNTRY = {
    'code': 'BR-AL', 'name': 'Alagoas', 'slug': 'brazil-alagoas', 'lang': 'pt', 'tz': 'America/Maceio',
    'future_branch': 'futuro',
    'publisher': {'name': 'Assembleia Legislativa do Estado de Alagoas', 'email': 'legislacao@al.al.leg.br.invalid'},
    'default_in_force_rule': {
        'text': 'Decreto-Lei 4.657/1942 (LINDB) art. 1: unless it says otherwise, a law takes effect 45 days after its '
                'official publication. The Emendas Constitucionais of Alagoas take effect on their publication; this '
                'record dates the compiled Constituição by the date of the latest Emenda it includes, as that Emenda '
                'prints it.',
        'source': 'https://www.planalto.gov.br/ccivil_03/decreto-lei/del4657compilado.htm'},
    'licence_note': LIC,
}
DECISIONS = [
    'The Constituição do Estado de Alagoas (promulgated 5 October 1989) is given only as its text in force, as compiled '
    'by the Assembleia Legislativa up to Emenda Constitucional nº 52/2024, credited to the Assembly as the oldest '
    'version available, and dated by the date that Emenda prints (Sala das Sessões, Maceió, 15 October 2024; it takes '
    'effect on publication). The wordings in between are not reconstructed yet, so no earlier version is given rather '
    'than a wrong one.',
    'The compiled edition prints the text in force in body type (Arial 10.5 pt) and each superseded wording '
    '("REDAÇÃO ORIGINAL: ...") and editorial note ("NOTA: ...") in small grey italics (Arial Italic 9 pt): the record '
    'keeps the body type only. The parenthetical notes the body type itself carries, such as "(Redação dada pela '
    'Emenda Constitucional nº 23/2001)" or "(Redação revogada pela ...)", are kept as printed: they are how the '
    'compiled text marks a provision as amended or revoked.',
    'One file per Art. (articles of the Ato das Disposições Constitucionais Transitórias as adt-*); headings of the '
    'Títulos, Capítulos, Seções and Subseções stand above the first article under them. The edition\'s lines are '
    'joined into paragraphs (a paragraph starts at the first-line indent); a word broken at a line end after a hyphen '
    'keeps its hyphen ("reger-se", "Vice-Prefeito": every such break in this edition is a real hyphen). The Emendas '
    'printed after the text, the index and the front matter are left out.',
]
AI = ["Claude Code (claude-opus-5-5) wrote Lexifina's code and chose the sources. No model output is used as legal "
      "text or dates: every word comes from the Assembly's compiled edition."]


def raw_path(url):
    return CACHE / 'raw' / hashlib.sha256(url.encode()).hexdigest()


NUMBERED = re.compile(r'^(?:T[ÍI]TULO|CAP[ÍI]TULO|SE[ÇC][ÃA]O|SUBSE[ÇC][ÃA]O|LIVRO|PARTE)\s+(?:[IVXLCDM]+|\d+|[ÚU]NIC[OA])\b', re.I)


def paragraphs(ls):
    """-> [(kind, text)]: 'h3' for headings, 'p' for paragraphs. A heading is a centred line in bold (or a centred
    "Da/Do ..." name with no full stop); a heading name broken over two lines is joined (not after a numbered
    "TÍTULO I", "Seção II" line). Other centred lines (place and date, signatures) are paragraphs."""
    out, cur, prev_head = [], None, False
    for l in ls:
        if not l['body']:
            continue
        x, t = round(l['x0']), l['text']
        if x > 95 and not t.endswith('.') and (l['bold'] or re.match(r'^D[ao]s? [A-ZÀ-Ú]', t)):
            if cur:
                out.append(('p', cur))
                cur = None
            if prev_head and not NUMBERED.match(out[-1][1]) and not NUMBERED.match(t):
                out[-1] = ('h3', out[-1][1] + ' ' + t)
            else:
                out.append(('h3', t))
            prev_head = True
            continue
        prev_head = False
        if x >= 80 or cur is None:  # first-line indent (or a centred line): a new paragraph
            if cur:
                out.append(('p', cur))
            cur = t
            continue
        cur = cur + t if re.search(r'\w-$', cur) else cur + ' ' + t
    if cur:
        out.append(('p', cur))
    return out


def ec_date(path):
    """The date the last Emenda in the edition prints (its Sala das Sessões line)."""
    import pymupdf
    d = pymupdf.open(path)
    t = re.sub(r'\s+', ' ', ' '.join(d[i].get_text() for i in range(d.page_count - 3, d.page_count)))
    assert 'Nº 52/2024' in t, 'EC 52 not at the end'
    m = list(LONG.finditer(t))[-1]
    return f'{int(m.group(3)):04d}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}'


def constitution():
    p = raw_path(CON_PAGE)  # the page redirects (al.al.leg.br -> sapl) to the PDF: cached under the page's URL
    b = p.read_bytes()
    assert b[:5] == b'%PDF-', 'not the PDF'
    ls = alread.lines(str(p), FIRST, LAST)
    units = units_of(paragraphs(ls), adt=True)
    frm = ec_date(str(p))
    law = 'constituicao-1989'
    laws = {law: {'label': 'Constituição do Estado de Alagoas', 'title': 'Constituição do Estado de Alagoas',
                  'kind': 'law', 'enacted': '1989-10-05', 'published': '1989-10-05', 'url': CON_PAGE,
                  'temporary_until': None, 'restores': None, 'note': None}}
    v = {'from': frm, 'source_url': CON_PAGE, 'sha256': sha(b), 'units': units,
         'note': (f'Text in force as compiled by the Assembleia Legislativa do Estado de Alagoas up to Emenda '
                  f'Constitucional nº 52/2024 (dated {frm}); PDF {CON_URL}. Superseded wordings and editorial notes '
                  f'(small italics in the edition) are left out.')}
    act = {'slug': 'constituicao', 'short': 'CE-AL', 'title': 'Constituição do Estado de Alagoas', 'url': CON_PAGE,
           'first_law': None, 'earlier_laws': [law], 'versions': [v]}
    return act, laws


def part(name, acts, laws, today, src, decisions=None):
    c = {'country': COUNTRY,
         'sources': [{'name': src, 'url': SITE, 'retrieved': today, 'licence': LIC,
                      'notes': f'{len(acts)} acts in this part.'}],
         'laws': laws, 'acts': acts, 'applies': [], 'decisions': decisions or DECISIONS, 'ai_use': AI}
    return write_part(HERE / 'corpus.d', name, c)


# ---- Leis Complementares (SAPL records, each with its texto_integral PDF) ----

LC_DECISIONS = [
    'Leis Complementares: the SAPL of the Assembleia Legislativa lists each one with a PDF of its text '
    '(texto_integral). Scanned PDFs without a text layer are left out. A text that shows no alteration (no '
    '"Alterada pela ...", "Redação dada/acrescentada/revogada pela ..." note) is given as enacted, credited to the '
    'act and dated by its publication in the Diário Oficial do Estado as SAPL records it (or, when SAPL records no '
    'publication date, by its date), only when no later Lei Complementar listed in SAPL (its text, or for a scanned '
    'one its SAPL summary) cites it next to words of amendment or repeal. A compiled text (one that carries such '
    'notes) is given only as its text in force, credited to the Assembly, dated by the latest date its notes cite, '
    'and only when no later Lei Complementar cites it next to words of amendment or repeal after that date.',
    'In a compiled text the superseded wordings ("REDAÇÃO ORIGINAL: ...", "REDAÇÃO DADA PELA ...: ...") are printed '
    'in small type (8 pt against 12 pt): only the body type is kept; the notes the body type carries, such as '
    '"(Redação dada pela Lei Complementar n° 22, de 30.04.2002)", are kept as printed. The running header of later '
    'pages ("ESTADO DE ALAGOAS / GABINETE DO GOVERNADOR") is left out. Lines are joined into paragraphs (a paragraph '
    'starts after a blank line or at the first-line indent); table cells on one row are separated by " | ".',
    'One file per Art.; headings of the Títulos, Capítulos and Seções stand above the first article under them; '
    '"000-titulo" holds the heading, the title, the summary (ementa) and the enacting words. Text after the last '
    'article (place, date, signatures, annexes, and the notice "Este texto não substitui o publicado no DOE ..." '
    'where the PDF prints it) stays with the last article, as printed.',
    'Left out: 15 Leis Complementares whose PDFs are scans with no text layer; 17 that a later Lei Complementar '
    'amends, repeals or cites next to such words (a citation by number alone counts, so this errs towards leaving '
    'out); 2 compiled texts whose notes cite no date; and 2 whose tables the second PDF reader reads in a different '
    'order (left-out.json). An amendment by an ordinary Lei, or one made only by a Lei Complementar that is a scan, '
    'is seen only through the SAPL summary of that act.',
]
ALTER_NOTE = re.compile(r'\((?:Reda[çc][ãa]o|Acrescentad|Acrescid|Revogad|Inclu[íi]d|Suprimid|Renumerad|Alterad)'
                        r'[^()]*?(?:Lei|Emenda|LC)[^()]*\)', re.I)
CHANGE = re.compile(r'(?i)alter|revog|nova reda|acresc|suprim|modific|passa\w* a vigorar|passa\w* a viger|derrog')


def dates_any(s):
    out = [f'{int(y):04d}-{int(mo):02d}-{int(d):02d}' for d, mo, y in re.findall(r'\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b', s)
           if 1 <= int(mo) <= 12 and 1 <= int(d) <= 31]
    out += [f'{int(y):04d}-{MONTHS[mo.lower()]:02d}-{int(d):02d}' for d, mo, y in LONG.findall(s)]
    return out


def lc_url(r):
    return r['texto_integral'].replace('http://sapl.', 'https://sapl.', 1)


def lc_paragraphs(ls):
    """-> [(kind, text)]. A blank line (a line gap of more than 1.5 times the usual one) starts a paragraph; at the top
    of a page, a line starts one when the last line of the page before ended short of the right margin. A bold line
    set in from the left margin by more than 40 pt is a heading line (consecutive ones without a blank line between
    are one heading, except after a numbered "TÍTULO I", "CAPÍTULO II" line)."""
    body = [l for l in ls if l['body']]
    if not body:
        return []
    xs = [round(l['x0']) for l in body]
    margin = min(x for x in set(xs) if xs.count(x) >= 3) if any(xs.count(x) >= 3 for x in set(xs)) else min(xs)
    right = max(round(l['x1']) for l in body)
    gaps = sorted(l['gap_before'] for l in body if l['gap_before'])
    step = gaps[len(gaps) // 4] if gaps else 14
    out, cur, prev_head, prev = [], None, False, None
    for l in body:
        x, t = round(l['x0']), l['text']
        if l['gap_before'] is None:
            new = prev is None or prev['x1'] < right - 30 or prev['page'] == l['page']
        else:
            new = l['gap_before'] > step * 1.5
        prev = l
        row = ' | ' in t  # a table row: a line of its own
        if l['bold'] and not alread_art(t) and not row and (x > margin + 40 or prev_head and not new):
            if cur:
                out.append(('p', cur))
                cur = None
            if prev_head and not new and not NUMBERED.match(out[-1][1]) and not NUMBERED.match(t):
                out[-1] = ('h3', out[-1][1] + ' ' + t)
            else:
                out.append(('h3', t))
            prev_head = True
            continue
        prev_head = False
        if new or cur is None or row or (cur and ' | ' in cur):
            if cur:
                out.append(('p', cur))
            cur = t
            continue
        cur = cur + t if re.search(r'\w-$', cur) else cur + ' ' + t
    if cur:
        out.append(('p', cur))
    return out


def alread_art(t):
    from br_lib import ART
    return bool(ART.match(t))


def cite_re(r):
    n, y = int(r['numero']), r['ano']
    return re.compile(rf'(?i)Lei\s+Complementar\s+(?:Estadual\s+)?(?:n(?:\s*[º°ºoª.]){{0,3}}\s*)?0*{n}(?!\d)'
                      rf'\s*(?:/\s*{y}|/\s*{y % 100:02d}|,?\s*de\s+[^;)]{{0,40}}?{y})')


def lc_text(r):
    p = raw_path(lc_url(r))
    if not p.exists():
        return None
    import pymupdf
    try:
        d = pymupdf.open(str(p))
    except Exception:
        return None
    return ' '.join(pg.get_text() for pg in d)


def lc_act(r, later):
    """-> (act, laws, why)"""
    p = raw_path(lc_url(r))
    if not p.exists():
        return None, {}, 'not fetched'
    b = p.read_bytes()
    if b[:5] != b'%PDF-':
        return None, {}, 'not a PDF'
    try:
        ls, dropped, d = alread.lc_lines(str(p))
    except Exception as e:
        return None, {}, f'unreadable: {e}'
    text = ' '.join(l['text'] for l in ls)
    if len(re.sub(r'\W', '', text)) < 200 * max(1, d.page_count) // 2:
        return None, {}, 'scanned (no text layer)'
    if any(not l['body'] and not l['small'] for l in ls):
        return None, {}, 'lines mixing body and small type'
    body = ' '.join(l['text'] for l in ls if l['body'])
    notes = ALTER_NOTE.findall(body)
    head = re.search(r'(?i)Alterad[ao]s? pel[ao]s?\s.{0,400}?(?=\b[A-ZÀ-Ú]{4,}\s+[A-ZÀ-Ú]{2,}|$)', body[:1500])
    small_old = any(l['small'] and re.match(r'(?i)REDA[ÇC][ÃA]O', l['text']) for l in ls)
    compiled = bool(notes or head or small_old)
    n, y = int(r['numero']), r['ano']
    first = r.get('data_publicacao') or r.get('data')
    if not first:
        return None, {}, 'no date'
    alter = sorted(x for s in notes + ([head.group(0)] if head else []) for x in dates_any(s) if x > first)
    if compiled and not alter:
        return None, {}, 'compiled text whose notes cite no date'
    since = alter[-1] if alter else first
    c = cite_re(r)
    # conservative: a citation by number alone ("Lei Complementar nº 41", "LC nº 41") also counts, unless marked federal
    loose = re.compile(rf'(?i)(?:Lei\s+Complementar|LC)\s+(?!Federal)(?:Estadual\s+)?n(?:\s*[º°ºoª.]){{1,3}}\s*0*{n}(?![\d.,]\d)(?!\d)')
    for o in later:
        if (o.get('data_publicacao') or o.get('data') or '') <= since:
            continue
        hay = (lc_text(o) or '') + ' ' + ' '.join(str(o.get(k) or '') for k in ('ementa', 'indexacao', 'observacao'))
        hay = re.sub(r'\s+', ' ', hay)
        for m in list(c.finditer(hay)) + list(loose.finditer(hay)):
            if CHANGE.search(hay[max(0, m.start() - 250):m.end() + 80]):
                return None, {}, f'touched later: LC {o["numero"]}/{o["ano"]}'
    units = units_of(lc_paragraphs(ls), adt=False)
    if not any(k.startswith('art-') for k in units):
        return None, {}, 'no articles found'
    url = f'https://sapl.al.al.leg.br/norma/{r["id"]}'
    key = f'lc-{y}-{n:03d}'
    label = f'Lei Complementar nº {n}, de {y}'
    ementa = re.sub(r'\s+', ' ', r.get('ementa') or '').strip()
    laws = {key: {'label': label, 'title': ementa or label, 'kind': 'law', 'enacted': r.get('data'),
                  'published': r.get('data_publicacao'), 'url': url, 'temporary_until': None, 'restores': None,
                  'note': None}}
    v = {'from': since, 'source_url': lc_url(r), 'sha256': sha(b), 'units': units}
    if alter:
        v['note'] = (f'Text in force as compiled in the PDF the Assembly\'s SAPL holds for {label}; its notes cite '
                     f'{len(set(alter))} alteration date(s), the latest {alter[-1]}. Superseded wordings (small type) '
                     f'are left out.')
    else:
        v['note'] = (f'As enacted, from the PDF the Assembly\'s SAPL holds for {label}; dated by its '
                     f'{"publication in the Diário Oficial do Estado" if r.get("data_publicacao") else "date (SAPL records no publication date)"}.')
    act = {'slug': key, 'short': f'LC {n}/{y}', 'title': label, 'url': url,
           'first_law': None if alter else key, 'earlier_laws': [key] if alter else [], 'versions': [v]}
    return act, laws, 'in (compiled)' if alter else 'in (as enacted)'


def lcs(today, size, write):
    idx = json.loads((CACHE / 'lc-index.json').read_text(encoding='utf-8'))
    idx.sort(key=lambda r: (r.get('data') or str(r['ano']), int(re.sub(r'\D', '', r['numero']) or 0)))
    res = []
    for i, r in enumerate(idx):
        act, laws, why = lc_act(r, idx[i + 1:])
        res.append((r, act, laws, why))
        print(r['numero'], r['ano'], '->', why)
    if any(why == 'not fetched' for _, _, _, why in res):
        print('not every LC fetched yet: no part written')
        return
    ins = [(a, l) for _, a, l, _ in res if a]
    (HERE / '.tmp').mkdir(exist_ok=True)
    (HERE / '.tmp' / 'lc-all.json').write_text(json.dumps({'acts': [a for a, _ in ins]}, ensure_ascii=False),
                                               encoding='utf-8')  # for check_letters.py --left-out
    lo_p = HERE / 'left-out.json'
    left_out = json.loads(lo_p.read_text(encoding='utf-8')) if lo_p.exists() else {}
    for a, _ in ins:
        if a['slug'] in left_out:
            print(a['slug'], '-> left out:', left_out[a['slug']])
    ins = [(a, l) for a, l in ins if a['slug'] not in left_out]
    print(len(ins), 'in of', len(res))
    if write:
        for k in range(0, len(ins), size):
            chunk = ins[k:k + size]
            laws = {}
            for _, l in chunk:
                laws.update(l)
            print(part(f'20-lc-{k // size + 1:02d}', [a for a, _ in chunk], laws, today,
                       'Assembleia Legislativa do Estado de Alagoas: SAPL records of the Leis Complementares and their PDFs',
                       LC_DECISIONS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--today', required=True)
    ap.add_argument('--only', default='')
    ap.add_argument('--part-size', type=int, default=8)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    if a.only in ('', 'constituicao'):
        act, laws = constitution()
        print(len(act['versions'][0]['units']), 'units, from', act['versions'][0]['from'])
        print(part('10-constituicao', [act], laws, a.today,
                   'Assembleia Legislativa do Estado de Alagoas: the compiled Constituição (PDF, SAPL)'))
    if a.only in ('', 'lc'):
        lcs(a.today, a.part_size, a.write)


if __name__ == '__main__':
    main()
