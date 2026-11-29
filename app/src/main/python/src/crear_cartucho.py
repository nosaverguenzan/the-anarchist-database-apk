import hashlib, os, re, sqlite3, sys

def construir(carpeta, nombre):
    base = os.path.expanduser("~/ecosistema_demotico/cartuchos")
    db_c = os.path.join(base, f"{nombre}.sqlite")
    db_cat = os.path.join(base, f"{nombre}.cat.sqlite")
    c = sqlite3.connect(db_c); cat = sqlite3.connect(db_cat)
    c.executescript("CREATE TABLE corpus_doctrinal(id INTEGER PRIMARY KEY, archivo_origen TEXT, indice_fragmento INT, contenido TEXT, sha256_fragmento TEXT); CREATE VIRTUAL TABLE corpus_fts USING fts5(contenido, content='corpus_doctrinal', content_rowid='id', tokenize='unicode61 remove_diacritics 2'); CREATE TRIGGER ai AFTER INSERT ON corpus_doctrinal BEGIN INSERT INTO corpus_fts(rowid,contenido) VALUES(new.id,new.contenido); END;")
    cat.executescript("CREATE TABLE obras(id INTEGER PRIMARY KEY, archivo TEXT, autor TEXT, titulo TEXT, frag_inicio INT, frag_fin INT); CREATE TABLE capitulos(id INTEGER PRIMARY KEY, obra_id INT, archivo TEXT, titulo_cap TEXT, frag_inicio INT);")
    idx = 0
    for fn in sorted(os.listdir(carpeta)):
        if not fn.endswith((".txt", ".md")): continue
        txt = open(os.path.join(carpeta, fn), encoding="utf-8", errors="ignore").read()
        ini = idx
        for i in range(0, len(txt), 1000):
            frag = txt[i:i+1200].strip()
            if frag:
                c.execute("INSERT INTO corpus_doctrinal VALUES(NULL,'cartucho',?,?,?)", (idx, frag, hashlib.sha256(frag.encode()).hexdigest()))
                idx += 1
        cat.execute("INSERT INTO obras VALUES(NULL,'cartucho','Archivo Local',?,?,?)", (fn, ini, max(ini, idx-1)))
    c.commit(); cat.commit(); c.close(); cat.close()
    print(f"Cartucho listo: {db_c} ({idx} fragmentos)")

if __name__ == "__main__":
    construir(sys.argv[1], sys.argv[2])
