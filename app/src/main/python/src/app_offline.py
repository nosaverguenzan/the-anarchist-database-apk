
def _hilo_rss_aleatorio():
    import random, time, datetime, threading
    def _worker():
        time.sleep(6)
        while True:
            try:
                raw = json.loads(open(FEEDS_PATH, encoding="utf-8").read()) if os.path.exists(FEEDS_PATH) else []
                items = raw["feeds"] if isinstance(raw, dict) and "feeds" in raw else raw
                urls = [x.get("url") if isinstance(x, dict) else str(x) for x in items if x]
                for u_rss in random.sample(urls, min(3, len(urls))):
                    try: crawlear(u_rss)
                    except Exception: pass
                if urls:
                    open(BASE + "/last_sync.txt", "w", encoding="utf-8").write(datetime.datetime.now().strftime("%d/%m/%Y %H:%M") + " (auto)")
            except Exception: pass
            time.sleep(900)
    threading.Thread(target=_worker, daemon=True).start()

import urllib.parse
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nucleo_v73 import ejecutar_auditoria_v73
from ingestar_rss import crawlear, sincronizar_todos, purgar_morralla, FEEDS_PATH
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib, json, os, sqlite3
from urllib.parse import parse_qs, urlparse
from triada_institucional import repartir_plusvalia_fiduciaria
from exportar_obra import generar_epub, generar_md
from limpiador_texto import unir_sin_solape, limpiar_fragmento_visual

BASE = os.path.expanduser("~/ecosistema_demotico")
CART_DIR = os.path.join(BASE, "cartuchos")
CFG_PATH = os.path.join(BASE, "config_nodo.json")
DB_E = os.path.join(BASE, "db", "estado_lector.sqlite")
HTML = os.path.join(BASE, "src", "interfaz.html")

def coincide_idioma(txt, lg):
    if not lg: return True
    t = " " + txt.lower() + " "
    pistas = {
        "es": (" el ", " la ", " los ", " las ", " del ", " que ", " por ", " para ", " con ", " una "),
        "en": (" the ", " and ", " of ", " to ", " in ", " that ", " with ", " for ", " is "),
        "fr": (" les ", " des ", " dans ", " pour ", " est ", " avec ", " sur ", " une "),
        "it": (" il ", " che ", " per ", " non ", " sono ", " della ", " gli ", " una "),
        "de": (" der ", " die ", " das ", " und ", " ist ", " nicht ", " mit ", " für ")
    }
    return sum(1 for w in pistas.get(lg, ()) if w in t) >= 2

def p1(q, k, d=""):
    return next(iter(q.get(k, ())), d)

def get_cfg():
    return json.load(open(CFG_PATH, encoding="utf-8"))


def descomprimir_cartuchos_gz():
    import gzip, shutil, glob
    os.makedirs(CART_DIR, exist_ok=True)
    for gz in glob.glob(os.path.join(CART_DIR, "*.sqlite.gz")):
        dst = gz[:-3]
        if not os.path.exists(dst):
            with gzip.open(gz, "rb") as fi, open(dst, "wb") as fo:
                shutil.copyfileobj(fi, fo)
    c_act = get_cfg().get("cartucho_activo", "")
    if not c_act or not os.path.exists(os.path.join(CART_DIR, c_act)):
        sq = sorted([f for f in os.listdir(CART_DIR) if f.endswith(".sqlite") and not f.endswith(".cat.sqlite")])
        if sq:
            cfg = get_cfg(); cfg["cartucho_activo"] = sq[0]
            with open(CFG, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=2, ensure_ascii=False)

def rutas():
    c = get_cfg().get("cartucho_activo")
    p_c = os.path.join(CART_DIR, c)
    p_cat = os.path.join(CART_DIR, c.replace(".sqlite", ".cat.sqlite"))
    return p_c, (p_cat if os.path.exists(p_cat) else p_c)

def ro(p):
    c = sqlite3.connect(p)
    c.execute("PRAGMA query_only = ON")
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = sqlite3.connect(DB_E)
    c.executescript("CREATE TABLE IF NOT EXISTS mp(cart TEXT PRIMARY KEY, oid INT, frag INT); CREATE TABLE IF NOT EXISTS hist(k TEXT PRIMARY KEY, ult INT, ok INT);")
    c.commit(); c.close()
class App(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def j(self, d):
        r = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8"); self.end_headers(); self.wfile.write(r)
    def do_GET(self):
      try:
        u = urlparse(self.path); q = parse_qs(u.query); cfg = get_cfg(); db_c, db_cat = rutas()
        if u.path == "/llms.txt":
            self.send_response(200); self.send_header("Content-Type", "text/plain; charset=utf-8"); self.end_headers(); self.wfile.write(open(os.path.join(BASE, "llms.txt"), "rb").read()); return
        elif u.path == "/api/simular_v63":
            self.j(ejecutar_auditoria_v73()); return
        elif u.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(open(HTML, "rb").read())
        elif u.path == "/api/config":
            cs = sorted([f for f in os.listdir(CART_DIR) if f.endswith(".sqlite") and not f.endswith(".cat.sqlite")])
            self.j({"cfg": cfg, "cartuchos": cs})
        elif u.path == "/api/buscar":
            c = ro(db_c); cat = ro(db_cat)
            q_str = p1(q, "q")
            ord_sql = "bm25(corpus_fts)" if '"' in q_str else "RANDOM()"
            rows = c.execute(f"SELECT d.archivo_origen, d.indice_fragmento, d.contenido, d.sha256_fragmento FROM corpus_fts JOIN corpus_doctrinal d ON corpus_fts.rowid=d.id WHERE corpus_fts MATCH ? ORDER BY {ord_sql} LIMIT 180 OFFSET ?", (q_str, int(p1(q,"off","0")))).fetchall()
            v, v_ob, out = set(), set(), []
            lg = p1(q, "lang")
            for f in rows:
                if not coincide_idioma(f["contenido"], lg): continue
                h = f["sha256_fragmento"]
                if h in v or hashlib.sha256(f["contenido"].encode()).hexdigest() != h: continue
                v.add(h)
                ob = cat.execute("SELECT id, autor, titulo, frag_inicio, frag_fin FROM obras WHERE archivo=? AND frag_inicio<=? AND frag_fin>=? LIMIT 1", (f["archivo_origen"], f["indice_fragmento"], f["indice_fragmento"])).fetchone()
                cap = cat.execute("SELECT titulo_cap, frag_inicio FROM capitulos WHERE archivo=? AND frag_inicio<=? ORDER BY frag_inicio DESC LIMIT 1", (f["archivo_origen"], f["indice_fragmento"])).fetchone()
                pag = ((f["indice_fragmento"] - ob["frag_inicio"]) // 2) + 1 if ob else 1
                tot_p = max(1, ((ob["frag_fin"] - ob["frag_inicio"]) // 2) + 1) if ob else 1
                au = ob["autor"] if (ob and ob["autor"] not in ("Autoría Histórica", "Archivo")) else ""
                out.append({"obra_id": ob["id"] if ob else 1, "obra_inicio": ob["frag_inicio"] if ob else 0, "cap_inicio": cap["frag_inicio"] if cap else f["indice_fragmento"], "tiene_cap": bool(cap), "autor": au, "obra": ob["titulo"] if ob else f["archivo_origen"], "capitulo": cap["titulo_cap"] if cap else "Sección general", "pagina": f"Pág. {pag} de {tot_p}", "fuente": f["archivo_origen"], "sha256": h, "texto": limpiar_fragmento_visual(f["contenido"])})
                if ob and ob["id"] in v_ob: continue
                if ob: v_ob.add(ob["id"])
                if len(out) >= 35: break
            c.close(); cat.close(); self.j(out)
        elif u.path == "/api/catalogo":
            cat = ro(db_cat); l = p1(q,"letra"); f = f"{l}%" if l else f"%{p1(q,'q')}%"
            obs = cat.execute("SELECT MIN(id) as id, MIN(archivo) as archivo, MAX(autor) as autor, titulo, MIN(frag_inicio) as frag_inicio, MAX(frag_fin) as frag_fin FROM obras WHERE autor LIKE ? OR titulo LIKE ? GROUP BY LOWER(titulo) ORDER BY (CASE WHEN ?='rss_feed.sqlite' THEN -MIN(id) ELSE 0 END), (CASE WHEN UPPER(SUBSTR(TRIM(titulo),1,1)) BETWEEN 'A' AND 'Z' THEN 0 ELSE 1 END), TRIM(titulo) ASC LIMIT 1000", (cfg.get("cartucho_activo"), f, f)).fetchall(); cat.close()
            e = sqlite3.connect(DB_E); e.row_factory = sqlite3.Row; hs = {r["k"]: dict(r) for r in e.execute("SELECT * FROM hist").fetchall()}; e.close()
            ca = cfg.get("cartucho_activo")
            self.j({"obras": [{"id": o["id"], "archivo": o["archivo"], "autor": "" if o["autor"] in ("Autoría Histórica","Archivo") else o["autor"], "titulo": o["titulo"], "paginas": max(1, ((o["frag_fin"]-o["frag_inicio"])//2)+1), "ultimo": hs.get(f"{ca}:{o['id']}",{}).get("ult", o["frag_inicio"]), "completado": bool(hs.get(f"{ca}:{o['id']}",{}).get("ok",0))} for o in obs]})
        elif u.path == "/api/capitulos":
            cat = ro(db_cat); cs = cat.execute("SELECT titulo_cap, MIN(frag_inicio) as frag_inicio FROM capitulos WHERE obra_id=? GROUP BY titulo_cap ORDER BY MIN(frag_inicio)", (int(p1(q,"oid","1")),)).fetchall(); cat.close()
            self.j([{"titulo": c["titulo_cap"], "inicio": c["frag_inicio"]} for c in cs])
        elif u.path == "/api/sig_capitulo":
            oid, fg = int(p1(q,"oid","1")), int(p1(q,"frag","0"))
            cat = ro(db_cat); nc = cat.execute("SELECT frag_inicio FROM capitulos WHERE obra_id=? AND frag_inicio>? ORDER BY frag_inicio LIMIT 1", (oid, fg)).fetchone()
            if nc: cat.close(); self.j({"oid": oid, "inicio": nc["frag_inicio"]}); return
            no = cat.execute("SELECT id, frag_inicio FROM obras WHERE id>? ORDER BY id LIMIT 1", (oid,)).fetchone(); cat.close()
            self.j({"oid": no["id"], "inicio": no["frag_inicio"]} if no else {})
        elif u.path == "/api/leer_obra":
            oid, ini = int(p1(q,"oid","1")), int(p1(q,"inicio","-1"))
            cat = ro(db_cat); ob = cat.execute("SELECT * FROM obras WHERE id=?", (oid,)).fetchone()
            sig = cat.execute("SELECT id, autor, titulo FROM obras WHERE id>? ORDER BY id LIMIT 1", (oid,)).fetchone(); cat.close()
            if not ob: self.j({"fragmentos": []}); return
            if ini < ob["frag_inicio"]: ini = ob["frag_inicio"]
            c = ro(db_c); rows = c.execute("SELECT indice_fragmento, contenido, sha256_fragmento FROM corpus_doctrinal WHERE archivo_origen=? AND indice_fragmento>=? AND indice_fragmento<=? ORDER BY indice_fragmento LIMIT 12", (ob["archivo"], ini, ob["frag_fin"])).fetchall(); c.close()
            fs = unir_sin_solape([{"indice": f["indice_fragmento"], "sha256": f["sha256_fragmento"], "texto": f["contenido"]} for f in rows])
            if fs:
                ult = fs[-1]["indice"]; ca = cfg.get("cartucho_activo"); e = sqlite3.connect(DB_E)
                e.execute("INSERT OR REPLACE INTO mp VALUES(?,?,?)", (ca, oid, ini))
                e.execute("INSERT OR REPLACE INTO hist VALUES(?,?,?)", (f"{ca}:{oid}", ult, 1 if ult>=ob["frag_fin"] else 0)); e.commit(); e.close()
            tit = f"{ob['autor']} — {ob['titulo']}" if ob["autor"] not in ("Autoría Histórica","Archivo","") else ob["titulo"]
            stit = (f"{sig['autor']} — {sig['titulo']}" if sig['autor'] not in ("Autoría Histórica","Archivo","") else sig['titulo']) if sig else ""
            self.j({"oid": oid, "siguiente_oid": sig["id"] if sig else None, "siguiente_titulo": stit, "titulo": tit, "fragmentos": fs})
        elif u.path == "/api/feeds":
            raw = json.loads(open(FEEDS_PATH, encoding="utf-8").read()) if os.path.exists(FEEDS_PATH) else []
            items = raw["feeds"] if isinstance(raw, dict) and "feeds" in raw else raw
            vistos = set(); norm = []
            for x in items:
                fu = (x.get("url") if isinstance(x, dict) else str(x)).strip()
                k = fu.rstrip("/").lower()
                if not fu or k in vistos: continue
                vistos.add(k)
                fn = (x.get("nombre") or x.get("fuente") or x.get("title") or fu) if isinstance(x, dict) else fu
                norm.append({"nombre": fn, "url": fu})
            sync_ts = open(BASE + "/last_sync.txt", encoding="utf-8").read().strip() if os.path.exists(BASE + "/last_sync.txt") else "Nunca"
            self.j({"feeds": norm, "last_sync": sync_ts}); return
        elif u.path == "/api/feeds/export_xml":
            raw = json.loads(open(FEEDS_PATH, encoding="utf-8").read()) if os.path.exists(FEEDS_PATH) else []
            items = raw["feeds"] if isinstance(raw, dict) and "feeds" in raw else raw
            opml = ET.Element("opml", version="2.0"); body = ET.SubElement(opml, "body")
            for x in items:
                fu = (x.get("url") if isinstance(x, dict) else str(x)).strip()
                fn = (x.get("nombre") or x.get("fuente") or fu) if isinstance(x, dict) else fu
                ET.SubElement(body, "outline", type="rss", text=fn, title=fn, xmlUrl=fu)
            blob = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(opml, encoding="utf-8")
            self.send_response(200); self.send_header("Content-Type", "text/x-opml; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="fuentes_anarchist_db.opml"')
            self.send_header("Content-Length", str(len(blob))); self.end_headers(); self.wfile.write(blob); return
        elif u.path == "/api/exportar":
            oid, fmt = int(p1(q,"oid","1")), p1(q,"fmt","epub")
            cat = ro(db_cat); ob = cat.execute("SELECT * FROM obras WHERE id=?", (oid,)).fetchone(); cat.close()
            c = ro(db_c); rows = c.execute("SELECT contenido FROM corpus_doctrinal WHERE archivo_origen=? AND indice_fragmento>=? AND indice_fragmento<=? ORDER BY indice_fragmento", (ob["archivo"], ob["frag_inicio"], ob["frag_fin"])).fetchall(); c.close()
            frags = unir_sin_solape([{"texto": r["contenido"]} for r in rows])
            if fmt == "print":
                cuerpo = "".join("<p>" + re.sub(r"(?m)^#\d+\s*·\s*[0-9a-f]{8,}\.{0,3}\s*", "", f["texto"]).replace("\n", "<br>") + "</p>" for f in frags)
                hp = "<!DOCTYPE html><html><head><meta charset=utf-8><title>Libro</title><style>body{font-family:Georgia,serif;line-height:1.6;max-width:700px;margin:20px auto;padding:0px 16px}h1{border-bottom:2px solid #111;padding-bottom:8px}</style></head><body><h1>" + ob["titulo"] + "</h1><hr>" + cuerpo + "<script>window.onload=()=>{if(window.AndroidNativo){AndroidNativo.imprimirPdf(document.querySelector('h1')?.textContent||'Obra', document.documentElement.outerHTML);}else{window.print();}}</script></body></html>"
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(hp.encode()); return
            blob = generar_epub(ob["autor"], ob["titulo"], frags) if fmt == "epub" else generar_md(ob["autor"], ob["titulo"], frags)
            self.send_response(200); self.send_header("Content-Type", "application/epub+zip" if fmt=="epub" else "text/markdown; charset=utf-8"); self.send_header("Content-Disposition", 'attachment; filename="' + re.sub(r'[^\w\s-]', '', ob['autor']+' - '+ob['titulo']).strip()[:80] + '.' + fmt + '"'); self.end_headers(); self.wfile.write(blob)
        elif u.path == "/api/marcapaginas":
            e = sqlite3.connect(DB_E); f = e.execute("SELECT oid, frag FROM mp WHERE cart=?", (cfg.get("cartucho_activo"),)).fetchone(); e.close()
            self.j({"oid": f[0], "inicio": f[1]} if f else {})
        elif u.path == "/api/simular_triada":
            cm, pg = repartir_plusvalia_fiduciaria(int(p1(q,"excedente","100000")), int(p1(q,"tau","1000")), {"Taller_A":240,"Taller_B":180,"Taller_C":120})
            self.j({"tokens": 0, "fondo_comun_tau": cm, "reparto_directo": pg})
      except Exception as _e:
        import traceback; self.j({"error": str(_e), "trace": traceback.format_exc(), "db_c": locals().get("db_c"), "db_cat": locals().get("db_cat")})

    def do_POST(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/api/feeds/add":
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
            url_n = (d.get("url") or "").strip()
            nom_n = (d.get("nombre") or url_n).strip()
            added = False
            if url_n:
                raw = json.loads(open(FEEDS_PATH, encoding="utf-8").read()) if os.path.exists(FEEDS_PATH) else []
                es_dict = isinstance(raw, dict) and "feeds" in raw
                items = raw["feeds"] if es_dict else raw
                vistos = {(x.get("url") if isinstance(x, dict) else str(x)).strip().rstrip("/").lower() for x in items}
                if url_n.rstrip("/").lower() not in vistos:
                    items.append({"nombre": nom_n, "url": url_n})
                    added = True
                    open(FEEDS_PATH, "w", encoding="utf-8").write(json.dumps({"feeds": items} if es_dict else items, ensure_ascii=False, indent=2))
                    import ingestar_rss; ingestar_rss.FEEDS_PATH = FEEDS_PATH
            self.j({"ok": True, "added": added}); return
        elif u.path == "/api/feeds/del":
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
            url_b = (d.get("url") or "").strip().rstrip("/").lower()
            raw = json.loads(open(FEEDS_PATH, encoding="utf-8").read()) if os.path.exists(FEEDS_PATH) else []
            es_dict = isinstance(raw, dict) and "feeds" in raw
            items = raw["feeds"] if es_dict else raw
            items = [x for x in items if (x.get("url") if isinstance(x, dict) else str(x)).strip().rstrip("/").lower() != url_b]
            open(FEEDS_PATH, "w", encoding="utf-8").write(json.dumps({"feeds": items} if es_dict else items, ensure_ascii=False, indent=2))
            import ingestar_rss; ingestar_rss.FEEDS_PATH = FEEDS_PATH
            self.j({"ok": True}); return
        elif u.path == "/api/feeds/import_xml":
            ln = int(self.headers.get("Content-Length", 0))
            root = ET.fromstring(self.rfile.read(ln))
            raw = json.loads(open(FEEDS_PATH, encoding="utf-8").read()) if os.path.exists(FEEDS_PATH) else []
            es_dict = isinstance(raw, dict) and "feeds" in raw
            items = raw["feeds"] if es_dict else raw
            vistos = {(x.get("url") if isinstance(x, dict) else str(x)).strip().rstrip("/").lower() for x in items}
            added = 0
            for el in root.iter():
                if el.tag.endswith("outline"):
                    xu = (el.attrib.get("xmlUrl") or el.attrib.get("xmlurl") or el.attrib.get("url") or "").strip()
                    xn = (el.attrib.get("title") or el.attrib.get("text") or xu).strip()
                    if xu and xu.rstrip("/").lower() not in vistos:
                        vistos.add(xu.rstrip("/").lower())
                        items.append({"nombre": xn, "url": xu})
                        added += 1
            open(FEEDS_PATH, "w", encoding="utf-8").write(json.dumps({"feeds": items} if es_dict else items, ensure_ascii=False, indent=2))
            import ingestar_rss; ingestar_rss.FEEDS_PATH = FEEDS_PATH
            self.j({"ok": True, "added": added}); return
        elif u.path == "/api/purgar_rss":
            self.j({"ok": True, "borradas": purgar_morralla()})
        elif u.path == "/api/sincronizar_rss":
            tot, ok_f, total_f = sincronizar_todos(); import datetime; open(BASE + "/last_sync.txt", "w", encoding="utf-8").write(datetime.datetime.now().strftime("%d/%m/%Y %H:%M"))
            self.j({"ok": True, "nuevos": tot, "activos": ok_f, "total": total_f})
        elif u.path == "/api/feeds":
            self.j(json.load(open(FEEDS_PATH)) if os.path.exists(FEEDS_PATH) else [])
        elif u.path == "/api/crawlear_rss":
            try:
                n, canal = crawlear(p1(q, "url"))
                self.j({"ok": True, "nuevos": n, "canal": canal})
            except Exception as ex:
                self.j({"ok": False, "error": str(ex)})
        elif u.path == "/api/cambiar_cartucho":
            cfg = get_cfg(); cfg["cartucho_activo"] = p1(q,"c"); json.dump(cfg, open(CFG_PATH,"w"), indent=2); self.j({"ok": True})
        elif u.path == "/api/reset_historial":
            e = sqlite3.connect(DB_E); e.executescript("DELETE FROM mp; DELETE FROM hist;"); e.commit(); e.close(); self.j({"ok": True})

if __name__ == "__main__":
    descomprimir_cartuchos_gz()
    init_db(); print("ACTIVO en http://127.0.0.1:8080"); ThreadingHTTPServer(("127.0.0.1", 8080), App).serve_forever()

def arrancar():
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        ThreadingHTTPServer(("127.0.0.1", 8080), App).serve_forever()
    except OSError as e:
        if getattr(e, "errno", 0) != 98: raise


def arrancar_android(fp):
    global BASE, CART_DIR, CFG_PATH, DB_E, HTML, FEEDS_PATH
    BASE = open(fp, encoding="utf-8").read().strip()
    os.makedirs(BASE + "/src", exist_ok=True)
    os.makedirs(BASE + "/db", exist_ok=True)
    CART_DIR = BASE + "/cartuchos"
    os.makedirs(CART_DIR, exist_ok=True)
    CFG_PATH = BASE + "/config_nodo.json"
    DB_E = BASE + "/db/estado_lector.sqlite"
    HTML = BASE + "/src/interfaz.html"
    FEEDS_PATH = BASE + "/feeds_rss.json"

    sdir = os.path.dirname(os.path.abspath(__file__))
    proot = os.path.dirname(sdir)
    for src_f, dst_f in [(sdir + "/interfaz.html", HTML), (proot + "/config_nodo.json", CFG_PATH), (proot + "/feeds_rss.json", FEEDS_PATH)]:
        if os.path.exists(src_f) and (dst_f == HTML or not os.path.exists(dst_f)):
            open(dst_f, "wb").write(open(src_f, "rb").read())

    # Sincronizar rutas reales del cartucho propio de RSS en ingestar_rss.py (DB_C, DB_CAT, BASE, FEEDS_PATH)
    import ingestar_rss
    ingestar_rss.BASE = BASE
    ingestar_rss.DB_C = os.path.join(CART_DIR, "rss_feed.sqlite")
    ingestar_rss.DB_CAT = os.path.join(CART_DIR, "rss_feed.cat.sqlite")
    ingestar_rss.FEEDS_PATH = FEEDS_PATH
    c_rss, cat_rss = ingestar_rss.init_rss()
    c_rss.close(); cat_rss.close()

    # Si el usuario importo catalogo_obras.sqlite, colocarlo como cerebro_demotico.cat.sqlite dentro de CART_DIR
    cat_dst = os.path.join(CART_DIR, "cerebro_demotico.cat.sqlite")
    for cand in (os.path.join(CART_DIR, "catalogo_obras.sqlite"), os.path.join(BASE, "db", "catalogo_obras.sqlite")):
        if os.path.exists(cand):
            os.replace(cand, cat_dst)

    # Seleccionar cerebro_demotico.sqlite si existe; si no, rss_feed.sqlite para que nunca arranque vacio
    c_data = json.load(open(CFG_PATH, encoding="utf-8")) if os.path.exists(CFG_PATH) else {}
    if os.path.exists(os.path.join(CART_DIR, "cerebro_demotico.sqlite")):
        c_data["cartucho_activo"] = "cerebro_demotico.sqlite"
    else:
        c_data["cartucho_activo"] = "rss_feed.sqlite"
    open(CFG_PATH, "w", encoding="utf-8").write(json.dumps(c_data, ensure_ascii=False, indent=2))

    init_db()
    _hilo_rss_aleatorio()
    arrancar()
