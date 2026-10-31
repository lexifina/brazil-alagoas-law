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
- Leis Complementares: SAPL lists 72 (tipo 2); every texto_integral fetched by 18:53 UTC (fetch.py lcs, 61 s apart,
  finished). 15 are scans (no text layer): out. parse.py --only lc: as enacted (dated data_publicacao, else data) when
  no alteration note and no later LC (text, or SAPL ementa/indexacao/observacao for scans) cites it with a year or by
  number alone next to amendment/repeal words; 17 touched later, 2 compiled with undated notes, 2 tables misread by
  xpdf (left-out.json) -> 36 in, all as enacted, parts 20-lc-01..05 (8,8,8,8,4). check_letters.py 0 failing;
  verify_parts_local clean (37 acts). PUBLISHed 2026-10-31 ~00:45 UTC.
- Repo: lexifina/brazil-alagoas-law created 2026-10-30 17:47 UTC; docs from docs-spec.json via br_docs.py.
- Next (not done): ordinary Leis (tipo 1), Emendas as acts; amendments by ordinary Leis are not checked.
