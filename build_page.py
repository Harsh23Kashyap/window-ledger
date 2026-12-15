"""Compose the page and complete local presentation editor infrastructure."""
from pathlib import Path
root=Path(__file__).resolve().parent
page=(root/'templates/page.html').read_text()
editor=(root/'templates/editor.html').read_text().replace('policy-margin-font-scale','window-ledger-font-scale')
editor=editor.replace('document.getElementById("workspace").contentEditable = "false";', 'document.getElementById("desk").contentEditable = "false";')
editor=editor.replace('const snapshot = content.cloneNode(true);','const snapshot = document.querySelector("main").cloneNode(true);')
editor=editor.replace('const styleEl = document.querySelector("head style");\n    const html =', 'snapshot.querySelectorAll("[contenteditable]").forEach(el => el.removeAttribute("contenteditable"));\n    snapshot.querySelectorAll("script").forEach(el => el.remove());\n    snapshot.querySelectorAll("*").forEach(el => { for (const a of Array.from(el.attributes)) if (a.name.startsWith("on")) el.removeAttribute(a.name); });\n    const styleEl = document.querySelector("head style");\n    const html =')
editor=editor.replace('"\\n</head>\\n<body>\\n" +', '"\\n</head>\\n<body class=\\\"" + document.body.className + "\\\">\\n" +')
editor=editor.replace('    // Fix for Keynote: ensure active slide accepts pointer events\n    content.querySelectorAll(".slide").forEach((s) => {\n      s.style.pointerEvents = "all";\n    });','')
editor=editor.replace('document.querySelector("head style")', 'document.getElementById("app-style")')
editor=editor.replace('editSnapshot = content.innerHTML;', 'editSnapshot = content.innerHTML;\n    editStyleSnapshot = document.getElementById("app-style").textContent;')
editor=editor.replace('editSnapshot = "",', 'editSnapshot = "", editStyleSnapshot = "",')
editor=editor.replace('content.innerHTML = editSnapshot;', 'content.innerHTML = editSnapshot;\n    document.getElementById("app-style").textContent = editStyleSnapshot;')
page=page.replace('<link rel="stylesheet" href="style.css">','<style id="app-style">'+ (root/'site/style.css').read_text()+'</style>')
import json
index_hash=json.loads((root/'SITE_DATA.json').read_text())['index_gzip_sha256']
page=page.replace('__INDEX_HASH__',index_hash)
svg='<svg viewBox="0 0 500 155" aria-hidden="true"><defs><linearGradient id="gain-fill"><stop stop-color="#315868"/><stop offset="1" stop-color="#547b88"/></linearGradient></defs><g>'
for i in range(15):
 x=20+i*32
 svg+=f'<g><path d="M{x} 24v104" stroke="#70838b" opacity=".25"/><path d="M{x} 132v5" stroke="#70838b"/></g>'
svg+='<rect class="gain-bar" x="20" y="35" width="450" height="28" rx="4" fill="url(#gain-fill)"/><rect class="loss-bar" x="20" y="88" width="55.67" height="28" rx="4" fill="#8e452f"/><path class="trace-stroke" d="M20 72H470" stroke="#65557d" fill="none" stroke-width="2"/></g></svg>'
page=page.replace('__HERO_SVG__',svg)
page=page.replace('</body>',editor+'</body>')
(root/'site/index.html').write_text(page)
print('Built page with complete local presentation editor; computed desk outside editable content.')
