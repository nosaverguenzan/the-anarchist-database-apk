import os, re, sqlite3
B = os.path.expanduser("~/ecosistema_demotico")
c_ro = sqlite3.connect(f"file:{B}/db/cerebro_demotico.sqlite?mode=ro", uri=True)
c_out = sqlite3.connect(f"{B}/db/catalogo_obras.sqlite")
c_out.executescript("DROP TABLE IF EXISTS obras; DROP TABLE IF EXISTS capitulos; CREATE TABLE obras(id INTEGER PRIMARY KEY AUTOINCREMENT, archivo TEXT, autor TEXT, titulo TEXT, frag_inicio INT, frag_fin INT); CREATE TABLE capitulos(id INTEGER PRIMARY KEY AUTOINCREMENT, obra_id INT, archivo TEXT, titulo_cap TEXT, frag_inicio INT); CREATE INDEX idx_o ON obras(archivo,frag_inicio,frag_fin); CREATE INDEX idx_c ON capitulos(obra_id,frag_inicio);")
re_lib = re.compile(r"={15,}\s*\n+#\s+([^\n]+)", re.M)
re_h1 = re.compile(r"^#\s+([^\n]+)$", re.M)
re_au = re.compile(r"^\s*-\s*\*\*Autor:\*\*\s*(.+)$", re.M)
re_h2 = re.compile(r"^#{2,3}\s+([^\n]+)$", re.M)
def ok(t):
    t = t.strip()
    return 3 <= len(t) <= 130 and not t.startswith(("/","*","#","http","`"))
for arch, mx in c_ro.execute("SELECT archivo_origen, MAX(indice_fragmento) FROM corpus_doctrinal GROUP BY archivo_origen ORDER BY archivo_origen"):
    obs, caps, act = [], [], None
    for idx, txt in c_ro.execute("SELECT indice_fragmento, contenido FROM corpus_doctrinal WHERE archivo_origen=? AND (instr(contenido,'#')>0 OR instr(contenido,'**Autor:**')>0) ORDER BY indice_fragmento", (arch,)):
        ml, ma = re_lib.search(txt), re_au.search(txt)
        if ml or (ma and re_h1.search(txt)):
            tit = (ml.group(1) if ml else re_h1.search(txt).group(1)).replace("**","").strip()
            if ok(tit) and not (act and act["titulo"].lower()==tit.lower() and idx-act["frag_inicio"]<=3):
                if act: act["frag_fin"]=max(act["frag_inicio"],idx-1); obs.append(act)
                act = {"archivo":arch,"autor":ma.group(1).strip()[:120] if ma else "Desconocido","titulo":tit,"frag_inicio":idx}
        elif act and act["autor"]=="Desconocido" and ma: act["autor"]=ma.group(1).strip()[:120]
        for m2 in re_h2.finditer(txt):
            ct = m2.group(1).replace("**","").strip()
            if ok(ct): caps.append((arch, ct, idx))
    if not act: act={"archivo":arch,"autor":"Desconocido","titulo":arch.replace(".md",""),"frag_inicio":0}
    act["frag_fin"]=mx; obs.append(act)
    for ob in obs:
        oid = c_out.execute("INSERT INTO obras(archivo,autor,titulo,frag_inicio,frag_fin) VALUES(?,?,?,?,?)",(ob["archivo"],ob["autor"],ob["titulo"],ob["frag_inicio"],ob["frag_fin"])).lastrowid
        co = [(oid,a,tc,fi) for (a,tc,fi) in caps if ob["frag_inicio"]<=fi<=ob["frag_fin"]]
        if co: c_out.executemany("INSERT INTO capitulos(obra_id,archivo,titulo_cap,frag_inicio) VALUES(?,?,?,?)", co)
c_out.commit(); print("OBRAS REALES:", c_out.execute("SELECT COUNT(*) FROM obras").fetchone())
