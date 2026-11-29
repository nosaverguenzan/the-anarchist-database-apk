import re

BASURA_RE = re.compile(
    r"(aparece primero en|the post .* appeared first on|read more|seguir leyendo|escucha el programa|descarga el audio|suscríbete|comparte esto|haz clic aquí|ver vídeo|watch video)",
    re.I,
)

def limpiar_y_filtrar_articulo(txt: str) -> str:
    lineas_ok = []
    for ln in txt.splitlines():
        ln = ln.strip()
        if len(ln) < 35:
            continue
        if ln.startswith(("http://", "https://", "#", "@", "Fuente:", "Imagen:", "Foto:", "Audio:", "Vídeo:")):
            continue
        if BASURA_RE.search(ln):
            continue
        # Descartar líneas que son casi todo enlaces o símbolos
        palabras = ln.split()
        if len(palabras) < 6:
            continue
        urls = sum(1 for w in palabras if "http" in w or "www." in w)
        if urls / len(palabras) > 0.2:
            continue
        lineas_ok.append(ln)

    limpio = "\n\n".join(lineas_ok)
    # Exigir mínimo 750 caracteres de prosa real y al menos 4 frases
    frases = [f for f in re.split(r"[.!?]+", limpio) if len(f.strip()) > 25]
    if len(limpio) < 750 or len(frases) < 4:
        return ""
    return limpio
