"""Private (not published). Fetches for the Alagoas build, one request at a time.

    python -X utf8 fetch.py get <url> [<url> ...]     # fetch (cached) and print status
    python -X utf8 fetch.py lcs                        # the Leis Complementares list + each texto_integral (SAPL)

sapl.al.al.leg.br: robots.txt `User-agent: *` `Crawl-delay: 60`, obeyed exactly: at least 60 s between the start of
one SAPL request and the next (state in .cache/last-sapl). Other hosts: at least 3 s apart. Redirects are not
followed automatically: each hop is a request of its own (and a SAPL hop waits 60 s). Cache: .cache/raw/<sha256(url)>
(+ .hdr), .cache/requests.jsonl. Stops on 403, 429, 5xx or a challenge page.
"""
import hashlib, json, os, subprocess, sys, time
from urllib.parse import urljoin, urlparse
from pathlib import Path

import psutil

psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
HERE = Path(__file__).resolve().parent
CACHE = HERE / '.cache'
RAW = CACHE / 'raw'
RAW.mkdir(parents=True, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
DELAY = {'sapl.al.al.leg.br': 61.0}


def wait(host):
    st = CACHE / f'last-{host}'
    d = DELAY.get(host, 3.5)
    last = float(st.read_text()) if st.exists() else 0.0
    w = d - (time.time() - last)
    if w > 0:
        time.sleep(w)
    st.write_text(str(time.time()))


def load_ok():
    try:
        line = (Path(os.environ['LOCALAPPDATA']) / 'gitlaw-cpu.log').read_text().strip().splitlines()[-1]
        kv = dict(x.split('=') for x in line.split()[1:])
        return int(kv['cpu5']) <= 92 and int(kv['ram']) <= 85
    except Exception:
        return True


def get(url, hops=6):
    for _ in range(hops):
        p = RAW / hashlib.sha256(url.encode()).hexdigest()
        h = Path(str(p) + '.hdr')
        if p.exists() and h.exists():
            hdr = h.read_text(encoding='utf-8', errors='replace')
        else:
            while not load_ok():
                time.sleep(30)
            host = urlparse(url).hostname
            wait(host)
            r = subprocess.run(['curl', '-sS', '--compressed', '-m', '300', '-A', UA, '-D', str(h), '-o', str(p) + '.tmp',
                                '-w', '%{http_code}', url], capture_output=True)
            code = r.stdout.decode().strip()
            with open(CACHE / 'requests.jsonl', 'a', encoding='utf-8') as f:
                f.write(json.dumps({'url': url, 'status': code, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}) + '\n')
            if code in ('403', '429') or code.startswith('5') or not code:
                raise SystemExit(f'{url}: HTTP {code} {r.stderr[-200:]!r}, stopping this host')
            b = Path(str(p) + '.tmp').read_bytes()
            if b'challenge' in b[:4000].lower() or b'cf-chl' in b[:4000]:
                raise SystemExit(f'{url}: challenge page, stopping')
            os.replace(str(p) + '.tmp', p)
            hdr = h.read_text(encoding='utf-8', errors='replace')
        first = hdr.split('\r\n', 1)[0] if '\r\n' in hdr else hdr.split('\n', 1)[0]
        code = first.split()[1] if len(first.split()) > 1 else ''
        if code.startswith('3'):
            loc = next((l.split(':', 1)[1].strip() for l in hdr.splitlines() if l.lower().startswith('location:')), None)
            url = urljoin(url, loc)
            continue
        return code, url, p
    raise SystemExit(f'too many redirects: {url}')


API = 'https://sapl.al.al.leg.br/api/norma/normajuridica/'


def lcs():
    """Every Lei Complementar record (the type id is found from the API's tipos list), then each texto_integral."""
    code, _, p = get('https://sapl.al.al.leg.br/api/norma/tiponormajuridica/?page_size=100')
    tipos = json.loads(p.read_bytes())['results']
    lc = next(t['id'] for t in tipos if 'complementar' in t['descricao'].lower())
    ec = next((t['id'] for t in tipos if 'emenda' in t['descricao'].lower()), None)
    if ec:  # the newest Emendas Constitucionais: is anything after the compiled text's EC 52/2024?
        get(f'{API}?tipo={ec}&ano=2025&page_size=100')
        get(f'{API}?tipo={ec}&ano=2026&page_size=100')
    rows, page = [], 1
    while True:
        code, _, p = get(f'{API}?tipo={lc}&page={page}&page_size=100')
        d = json.loads(p.read_bytes())
        rows += d['results']
        print('list page', page, len(rows), flush=True)
        if not d['pagination']['links'].get('next') if 'pagination' in d else not d.get('next'):
            break
        page += 1
    (CACHE / 'lc-index.json').write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding='utf-8')
    for r in sorted(rows, key=lambda r: (r.get('ano') or 0, int(r.get('numero') or 0) if str(r.get('numero') or '').isdigit() else 0)):
        if r.get('texto_integral'):
            code, u, p = get(urljoin(API, r['texto_integral']).replace('http://sapl.', 'https://sapl.', 1))  # its own 308
            print(r.get('ano'), r.get('numero'), code, p.stat().st_size, flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'get':
        for u in sys.argv[2:]:
            code, final, p = get(u)
            print(code, final, p.name, p.stat().st_size, flush=True)
    else:
        lcs()
