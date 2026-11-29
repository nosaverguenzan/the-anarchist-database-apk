import hashlib
import os
import sqlite3
import sys

DB_PATH = os.path.expanduser("~/ecosistema_demotico/db/cerebro_demotico.sqlite")

def buscar_offline(consulta: str, limite: int = 5):
    uri = f"file:{DB_PATH}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row

    sql = """
    SELECT
        d.id,
        d.archivo_origen,
        d.indice_fragmento,
        d.contenido,
        d.sha256_fragmento,
        bm25(corpus_fts) AS score_bm25
    FROM corpus_fts
    JOIN corpus_doctrinal d ON corpus_fts.rowid = d.id
    WHERE corpus_fts MATCH ?
    ORDER BY score_bm25
    LIMIT ?;
    """
    filas = conn.execute(sql, (consulta, limite)).fetchall()
    conn.close()

    resultados = []
    for f in filas:
        hash_calculado = hashlib.sha256(f["contenido"].encode("utf-8")).hexdigest()
        if hash_calculado != f["sha256_fragmento"]:
            raise RuntimeError(f"CORRUPCIÓN DETECTADA en fragmento ID {f['id']}")
        resultados.append({
            "archivo": f["archivo_origen"],
            "fragmento": f["indice_fragmento"],
            "sha256": f["sha256_fragmento"],
            "score": round(f["score_bm25"], 4),
            "texto": f["contenido"]
        })
    return resultados

if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "credito mutuo asamblea"
    print(f"\n=== CONSULTA OFFLINE (MODO RO): '{query}' ===\n")
    for idx, r in enumerate(buscar_offline(query), 1):
        print(f"[{idx}] {r['archivo']} (Frag #{r['fragmento']}) | SHA-256: {r['sha256']}")
        print(f"    Score BM25: {r['score']}")
        print(f"    Cita: {r['texto'][:350]}...\n")
