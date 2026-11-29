import hashlib
import json
import os
import sqlite3
import subprocess

BASE_DIR = os.path.expanduser("~/ecosistema_demotico")
DB_PATH = os.path.join(BASE_DIR, "db", "cerebro_demotico.sqlite")
TEMP_DIR = os.path.join(BASE_DIR, "temp")
RCLONE_REMOTE = "gdrive:Cerebro_Filosofico_Limpio"

TAMANO_CHUNK = 1200
SOLAPAMIENTO = 200

def inicializar_bd(conn):
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS tomos_maestros (
        archivo TEXT PRIMARY KEY,
        caracteres INTEGER NOT NULL,
        sha256_tomo TEXT NOT NULL CHECK(length(sha256_tomo) = 64),
        estado TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS corpus_doctrinal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        archivo_origen TEXT NOT NULL,
        indice_fragmento INTEGER NOT NULL,
        contenido TEXT NOT NULL,
        sha256_fragmento TEXT NOT NULL CHECK(length(sha256_fragmento) = 64),
        UNIQUE(archivo_origen, indice_fragmento)
    );

    CREATE VIRTUAL TABLE IF NOT EXISTS corpus_fts USING fts5(
        contenido,
        archivo_origen UNINDEXED,
        sha256_fragmento UNINDEXED,
        content='corpus_doctrinal',
        content_rowid='id',
        tokenize='unicode61 remove_diacritics 2'
    );

    CREATE TRIGGER IF NOT EXISTS corpus_ai AFTER INSERT ON corpus_doctrinal BEGIN
        INSERT INTO corpus_fts(rowid, contenido, archivo_origen, sha256_fragmento)
        VALUES (new.id, new.contenido, new.archivo_origen, new.sha256_fragmento);
    END;
    """)
    conn.commit()

def descargar_archivo(nombre_archivo):
    destino = os.path.join(TEMP_DIR, nombre_archivo)
    cmd = ["rclone", "copyto", f"{RCLONE_REMOTE}/{nombre_archivo}", destino]
    subprocess.run(cmd, check=True)
    return destino

def trocear_texto(texto, tamano=TAMANO_CHUNK, solape=SOLAPAMIENTO):
    inicio = 0
    largo = len(texto)
    idx = 0
    while inicio < largo:
        fin = min(inicio + tamano, largo)
        if fin < largo:
            corte = texto.rfind("\n", inicio + int(tamano * 0.7), fin)
            if corte == -1:
                corte = texto.rfind(" ", inicio + int(tamano * 0.7), fin)
            if corte != -1:
                fin = corte
        fragmento = texto[inicio:fin].strip()
        if fragmento:
            yield idx, fragmento
            idx += 1
        if fin >= largo:
            break
        inicio = max(fin - solape, inicio + 1)

def main():
    conn = sqlite3.connect(DB_PATH)
    inicializar_bd(conn)

    print("1. Descargando manifiesto_sha256.json desde Google Drive...")
    ruta_manifiesto = descargar_archivo("manifiesto_sha256.json")
    with open(ruta_manifiesto, "r", encoding="utf-8") as f:
        manifiesto = json.load(f)

    for entrada in manifiesto:
        archivo = entrada["archivo"]
        sha_esperado = entrada["sha256"]

        ya_procesado = conn.execute(
            "SELECT 1 FROM tomos_maestros WHERE archivo = ? AND estado = 'INDEXADO'",
            (archivo,)
        ).fetchone()
        if ya_procesado:
            print(f"[SALTADO] {archivo} ya está indexado.")
            continue

        print(f"\n[DESCARGANDO] {archivo}...")
        ruta_local = descargar_archivo(archivo)

        with open(ruta_local, "r", encoding="utf-8") as f:
            texto = f.read()

        sha_real = hashlib.sha256(texto.encode("utf-8")).hexdigest()
        if sha_real != sha_esperado:
            os.remove(ruta_local)
            raise RuntimeError(f"ALERTA DE INTEGRIDAD en {archivo}: esperado {sha_esperado}, obtenido {sha_real}")

        print(f"[VERIFICADO] SHA-256 OK ({sha_real[:12]}). Indexando en SQLite FTS5...")
        lote = []
        total_frags = 0
        for idx, frag in trocear_texto(texto):
            h_frag = hashlib.sha256(frag.encode("utf-8")).hexdigest()
            lote.append((archivo, idx, frag, h_frag))
            if len(lote) >= 5000:
                conn.executemany(
                    "INSERT INTO corpus_doctrinal (archivo_origen, indice_fragmento, contenido, sha256_fragmento) VALUES (?, ?, ?, ?)",
                    lote
                )
                total_frags += len(lote)
                lote.clear()

        if lote:
            conn.executemany(
                "INSERT INTO corpus_doctrinal (archivo_origen, indice_fragmento, contenido, sha256_fragmento) VALUES (?, ?, ?, ?)",
                lote
            )
            total_frags += len(lote)

        conn.execute(
            "INSERT OR REPLACE INTO tomos_maestros (archivo, caracteres, sha256_tomo, estado) VALUES (?, ?, ?, 'INDEXADO')",
            (archivo, len(texto), sha_real)
        )
        conn.commit()
        os.remove(ruta_local)
        print(f"[OK] {archivo}: {total_frags} fragmentos indexados y archivo temporal purgado.")

    conn.close()
    print("\n=== INGESTA COMPLETADA CON ÉXITO ===")

if __name__ == "__main__":
    main()
