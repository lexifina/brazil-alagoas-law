# brazil-alagoas-law (gitlaw-scraper-dell, 2026-10-30)

Private. Source: Assembleia Legislativa do Estado de Alagoas: www.al.al.leg.br ("Constituição Estadual" page redirects
to its SAPL) and SAPL sapl.al.al.leg.br (API /api/norma/normajuridica/, texto_integral PDFs).

- Gate (re-checked 2026-10-30 17:28 UTC, robots.txt alone first): www.al.al.leg.br `User-agent: *` `Disallow:` (open);
  SAPL `User-agent: *` `Crawl-delay: 60`, disallows only /materia/docacessorio/pdf|zip; no AI rule, no challenge, no
  terms restricting reuse. PASS. Every SAPL request is >= 61 s after the previous one (fetch.py, .cache/last-<host>).
- Constituição: the Assembly's compiled edition (constituicao_de_alagoas_ate_emenda_52.pdf, CorelDRAW, text layer)
  prints the text in force in body type (Arial 10.5 pt, ink 0x231f20) and every superseded wording ("REDAÇÃO
  ORIGINAL: ...") and note ("NOTA: ...") in Arial Italic 9 pt grey: the current wording IS marked, so it is
  buildable. alread.py keeps body type only; parse.py -> corpus.d/10-constituicao.json (288 arts + 46 ADCT arts,
  text in force dated 2024-10-15 = EC 52/2024's Sala das Sessões date, credited to the Assembly). SAPL lists no EC for
  2025/2026. check_letters.py (xpdf pdftotext -simple, independent of pymupdf; passes over only small-type note
  lines and folios) OK; verify_parts_local clean. PUBLISHed 2026-10-30.
- Leis Complementares: SAPL lists 72 (tipo 2). fetch.py lcs fetching every texto_integral at 61 s (PID in my-pids.txt).
  Many early ones are scans (Ghostscript, no text layer): left out. Word-export PDFs: as enacted when no alteration
  note and no later LC (text or SAPL summary) cites them next to amendment/repeal words; compiled ones (same 8 pt
  "REDAÇÃO ORIGINAL" convention) as text in force dated by the latest date their notes cite. Acts whose letters check
  fails (e.g. tables whose multi-line cells the two readers order differently) are left out (left-out.json).
- Repo: lexifina/brazil-alagoas-law created 2026-10-30 17:47 UTC (scaffold), docs from docs-spec.json via br_docs.py.
