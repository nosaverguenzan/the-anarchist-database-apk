import hashlib, html, io, zipfile

def generar_md(autor, titulo, fragmentos):
    cuerpo = "\n\n".join(f["texto"] for f in fragmentos)
    h = hashlib.sha256(cuerpo.encode("utf-8")).hexdigest()
    return f"# {autor} — {titulo}\n\n{cuerpo}\n\n---\nSHA-256 Verificado: {h}\n".encode("utf-8")

def generar_epub(autor, titulo, fragmentos):
    buf = io.BytesIO()
    cuerpo_html = "".join(f"<p>{html.escape(f['texto']).replace(chr(10), '<br/>')}</p>\n" for f in fragmentos)
    h = hashlib.sha256("".join(f["texto"] for f in fragmentos).encode("utf-8")).hexdigest()
    xhtml = f"""<?xml version="1.0" encoding="utf-8"?><html xmlns="http://w3.org"><head><title>{html.escape(titulo)}</title><style>body{{font-family:Georgia,serif;line-height:1.6;margin:5%}}h1{{border-bottom:2px solid #111;padding-bottom:8px}}.meta{{font-family:monospace;font-size:0.8em;color:#555}}</style></head><body><h1>{html.escape(titulo)}</h1><p><strong>{html.escape(autor)}</strong></p><hr/>{cuerpo_html}<hr/><p class="meta">SHA-256: {h}</p></body></html>"""
    opf = f"""<?xml version="1.0" encoding="utf-8"?><package xmlns="http://idpf.org" version="2.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org"><dc:title>{html.escape(titulo)}</dc:title><dc:creator>{html.escape(autor)}</dc:creator><dc:language>es</dc:language><dc:identifier id="uid">sha256:{h[:24]}</dc:identifier></metadata><manifest><item id="c1" href="libro.xhtml" media-type="application/xhtml+xml"/><item id="ncx" href="toc.ncx" media-type="application/x-nail+xml"/></manifest><spine toc="ncx"><itemref idref="c1"/></spine></package>"""
    ncx = f"""<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://daisy.org" version="2005-1"><docTitle><text>{html.escape(titulo)}</text></docTitle><navMap><navPoint id="n1" playOrder="1"><navLabel><text>{html.escape(titulo)}</text></navLabel><content src="libro.xhtml"/></navPoint></navMap></ncx>"""
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/content.opf", opf)
        z.writestr("OEBPS/toc.ncx", ncx)
        z.writestr("OEBPS/libro.xhtml", xhtml)
    return buf.getvalue()
