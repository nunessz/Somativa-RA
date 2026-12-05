"""Embute o .glb (base64) no index.html como cópia de reserva.

Assim o index.html funciona sozinho (ex.: aberto como anexo ou numa pré-visualização),
mesmo sem a pasta models/. Rode depois de regenerar o modelo:

    python3 tools/make_glb.py models/treinador-rcp-dea.glb
    python3 tools/embed_glb.py index.html models/treinador-rcp-dea.glb
"""
import base64, re, sys

html_path, glb_path = sys.argv[1], sys.argv[2]
html = open(html_path, encoding="utf-8").read()
b64 = base64.b64encode(open(glb_path, "rb").read()).decode()
pat = re.compile(r'(<script id="glb" type="application/octet-stream">)(.*?)(</script>)', re.S)
assert pat.search(html), "bloco <script id=\"glb\"> não encontrado"
html = pat.sub(lambda m: m.group(1) + b64 + m.group(3), html, count=1)
open(html_path, "w", encoding="utf-8").write(html)
print(f"{html_path}: modelo embutido ({len(b64) / 1024:.0f} KB em base64)")
