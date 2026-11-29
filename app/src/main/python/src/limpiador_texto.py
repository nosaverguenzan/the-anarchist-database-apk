import re

def limpiar_fragmento_visual(t: str) -> str:
    if '===============' in t:
        partes = re.split(r'={10,}', t)
        t = max(partes, key=len)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"^={5,}\s*$", "", t, flags=re.M)
    t = re.sub(r"^\*{3,}\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*-\s*\*\*(Autor|Idioma|Fecha|Fuente|Editorial):\*\*.*$", "", t, flags=re.M)
    t = re.sub(r"^#\s+.+$", "", t, flags=re.M)
    t = re.sub(r"^#{2,4}\s+(.+)$", r"\n【 \1 】\n", t, flags=re.M)
    t = t.replace("**", "")
    return re.sub(r"\n{3,}", "\n\n", t).strip()

def unir_sin_solape(fragmentos_ordenados: list) -> list:
    salida = []
    prev = ""
    for f in fragmentos_ordenados:
        txt = f["texto"]
        if prev:
            max_s = min(260, len(prev), len(txt))
            corte = 0
            for k in range(max_s, 25, -1):
                if prev.endswith(txt[:k]):
                    corte = k
                    break
            txt = txt[corte:].lstrip()
        prev = f["texto"]
        vis = limpiar_fragmento_visual(txt)
        if vis:
            salida.append({**f, "texto": vis})
    return salida
