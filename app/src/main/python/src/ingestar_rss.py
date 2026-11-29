from filtro_rss import limpiar_y_filtrar_articulo
import hashlib, html, io, json, os, re, socket, sqlite3, urllib.parse, urllib.request, xml.etree.ElementTree as ET, zipfile

_orig = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [x for x in _orig(*a, **k) if x == socket.AF_INET] or _orig(*a, **k)

BASE = os.path.expanduser("~/ecosistema_demotico")
DB_C = os.path.join(BASE, "cartuchos", "rss_feed.sqlite")
DB_CAT = os.path.join(BASE, "cartuchos", "rss_feed.cat.sqlite")
FEEDS_PATH = os.path.join(BASE, "feeds_rss.json")
UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/130.0 Mobile"}

def init_rss():
    c = sqlite3.connect(DB_C, timeout=30.0); cat = sqlite3.connect(DB_CAT, timeout=30.0)
    c.execute("PRAGMA journal_mode=WAL"); cat.execute("PRAGMA journal_mode=WAL")
    c.executescript("CREATE TABLE IF NOT EXISTS corpus_doctrinal(id INTEGER PRIMARY KEY, archivo_origen TEXT, indice_fragmento INT, contenido TEXT, sha256_fragmento TEXT UNIQUE); CREATE VIRTUAL TABLE IF NOT EXISTS corpus_fts USING fts5(contenido, content='corpus_doctrinal', content_rowid='id', tokenize='unicode61 remove_diacritics 2'); CREATE TRIGGER IF NOT EXISTS ai AFTER INSERT ON corpus_doctrinal BEGIN INSERT INTO corpus_fts(rowid,contenido) VALUES(new.id,new.contenido); END;")
    cat.executescript("CREATE TABLE IF NOT EXISTS obras(id INTEGER PRIMARY KEY, archivo TEXT, autor TEXT, titulo TEXT, frag_inicio INT, frag_fin INT); CREATE TABLE IF NOT EXISTS capitulos(id INTEGER PRIMARY KEY, obra_id INT, archivo TEXT, titulo_cap TEXT, frag_inicio INT);")
    c.commit(); cat.commit(); return c, cat

def limpiar_html(raw):
    s = re.sub(r"<(script|style|nav|header|footer|aside)[^>]*>[\s\S]*?</\1>", "", raw, flags=re.I)
    s = re.sub(r"</?(?:p|br|div|li|h[1-6]|blockquote)[^>]*>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()

def descargar_articulo(link):
    raw = urllib.request.urlopen(urllib.request.Request(link, headers=UA), timeout=15).read().decode("utf-8", errors="ignore")
    m = re.search(r"<article[^>]*>([\s\S]*?)</article>", raw, re.I) or re.search(r"<main[^>]*>([\s\S]*?)</main>", raw, re.I)
    bloque = m.group(1) if m else raw
    ps = [limpiar_html(p) for p in re.findall(r"<p[^>]*>([\s\S]*?)</p>", bloque, re.I)]
    ps = [p for p in ps if len(p) > 45 and "aparece primero en" not in p.lower()]
    return "\n\n".join(ps)

def texto_epub(url):
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read()
    partes = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in sorted(z.namelist()):
            if n.endswith((".xhtml", ".html", ".htm")): partes.append(limpiar_html(z.read(n).decode("utf-8", errors="ignore")))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(partes)).strip()

def resolver_xml(url):
    raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read()
    txt = raw.decode("utf-8", errors="ignore").lstrip()
    if txt.startswith(("<?xml", "<rss", "<feed")): return raw
    m = re.search(r'<link[^>]+type=["\']application/(?:rss|atom)\+xml["\'][^>]+href=["\']([^"\']+)["\']', txt, re.I)
    if m: return urllib.request.urlopen(urllib.request.Request(urllib.parse.urljoin(url, m.group(1)), headers=UA), timeout=15).read()
    for suf in ("/feed", "/rss.xml", "/feed.xml"):
        try:
            r2 = urllib.request.urlopen(urllib.request.Request(url.rstrip("/") + suf, headers=UA), timeout=10).read()
            if b"<rss" in r2[:400] or b"<feed" in r2[:400]: return r2
        except Exception: pass
    raise ValueError("Feed RSS/Atom no encontrado.")

def crawlear(url):
    c, cat = init_rss()
    root = ET.fromstring(resolver_xml(url))
    canal = (root.findtext("./channel/title") or root.findtext("{http://w3.org}title") or url).strip()
    items = root.findall(".//item") or root.findall(".//{http://w3.org}entry")
    idx = next(iter(c.execute("SELECT COALESCE(MAX(indice_fragmento)+1, 0) FROM corpus_doctrinal").fetchone()), 0)
    nuevos = 0
    for it in items:
        raw_tit = (it.findtext("title") or it.findtext("{http://w3.org}title") or "Sin título").strip()
        au, tit = raw_tit.split(" - ", 1) if " - " in raw_tit else ((it.findtext("{http://purl.org}creator") or canal).strip(), raw_tit)
        link = (it.findtext("link") or "").strip()
        if not link:
            lk_el = it.find("{http://w3.org}link")
            if lk_el is not None: link = lk_el.attrib.get("href", "")
        enc = it.find("enclosure")
        epub_url = enc.attrib.get("url", "") if (enc is not None and "epub" in enc.attrib.get("type", "")) else ""
        txt = ""
        if epub_url:
            try: txt = texto_epub(epub_url)
            except Exception: txt = ""
        if len(txt) < 200:
            raw = it.findtext("{http://purl.org}encoded") or it.findtext("description") or it.findtext("{http://w3.org}content") or ""
            txt = limpiar_html(raw)
        if link and (len(txt) < 1600 or "aparece primero en" in txt.lower() or txt.endswith(("...", "…"))):
            try:
                full = descargar_articulo(link)
                if len(full) > len(txt): txt = full
            except Exception: pass
        txt = limpiar_y_filtrar_articulo(txt)
        if not txt: continue
        ini = idx
        for i in range(0, len(txt), 1100):
            frag = txt[i:i+1100].strip()
            h = hashlib.sha256(frag.encode()).hexdigest()
            if cat.execute("SELECT 1 FROM obras WHERE LOWER(TRIM(titulo))=?", (tit.lower().strip(),)).fetchone(): break
            if c.execute("SELECT 1 FROM corpus_doctrinal WHERE sha256_fragmento=?", (h,)).fetchone(): continue
            c.execute("INSERT INTO corpus_doctrinal VALUES(NULL,?,?,?,?)", (canal[:80], idx, frag, h))
            idx += 1
        if idx > ini:
            cat.execute("INSERT INTO obras VALUES(NULL,?,?,?,?,?)", (canal[:80], au[:100], tit[:160], ini, idx - 1))
            nuevos += 1
    c.commit(); cat.commit(); c.close(); cat.close()
    feeds = json.load(open(FEEDS_PATH)) if os.path.exists(FEEDS_PATH) else []
    if url not in feeds: feeds.append(url); json.dump(feeds, open(FEEDS_PATH, "w"), indent=2)
    return nuevos, canal

from concurrent.futures import ThreadPoolExecutor
def sincronizar_todos():
    feeds = json.load(open(FEEDS_PATH)) if os.path.exists(FEEDS_PATH) else []
    tot, ok_f = 0, 0
    def job(u):
        try: return crawlear(u)
        except Exception: return 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for n in ex.map(job, feeds):
            if n > 0: tot += n; ok_f += 1
    return tot, ok_f, len(feeds)

def purgar_morralla():
    c, cat = init_rss()
    obras = cat.execute("SELECT id, titulo, frag_inicio, frag_fin FROM obras").fetchall()
    vistos, borradas = set(), 0
    for oid, tit, fi, ff in obras:
        frags = [x[0] for x in c.execute("SELECT contenido FROM corpus_doctrinal WHERE indice_fragmento BETWEEN ? AND ? ORDER BY indice_fragmento", (fi, ff)).fetchall()]
        limpio = limpiar_y_filtrar_articulo("\n\n".join(frags))
        clave = tit.lower().strip()
        if not limpio or clave in vistos:
            c.execute("DELETE FROM corpus_doctrinal WHERE indice_fragmento BETWEEN ? AND ?", (fi, ff))
            cat.execute("DELETE FROM obras WHERE id=?", (oid,))
            borradas += 1
        else:
            vistos.add(clave)
    c.commit(); cat.commit()
    c.execute("INSERT INTO corpus_fts(corpus_fts) VALUES('rebuild')"); c.commit()
    c.close(); cat.close()
    return borradas
