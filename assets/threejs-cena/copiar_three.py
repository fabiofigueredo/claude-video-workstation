"""Copia o three.js instalado pela skill para lib/three/ desta pasta (ou de outra), com os addons usados.

  python copiar_three.py --root D:/IA [--dest <pasta do projeto HyperFrames>] [--addon geometries/RoundedBoxGeometry.js ...]

Sem --addon, copia os addons que aparecem nos imports "three/addons/..." dos .html e .js do destino.
"""
import argparse, posixpath, re, shutil
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--root", required=True, help="raiz das ferramentas (onde fica motion/node_modules/three)")
p.add_argument("--dest", default=str(Path(__file__).parent))
p.add_argument("--addon", action="append", default=[])
a = p.parse_args()
src = Path(a.root) / "motion/node_modules/three"
dest = Path(a.dest) / "lib/three"
(dest / "addons").mkdir(parents=True, exist_ok=True)
for f in ("three.module.js", "three.core.js"):
    shutil.copy2(src / "build" / f, dest / f)
wanted = set(a.addon)
if not wanted:
    for f in list(Path(a.dest).rglob("*.html")) + list(Path(a.dest).rglob("*.js")):
        if "lib" in f.parts:
            continue
        wanted |= set(re.findall(r"three/addons/([\w/.-]+\.js)", f.read_text(encoding="utf-8", errors="ignore")))
done, todo = set(), list(wanted)
while todo:                      # addons import other addons with relative paths: follow them
    rel = todo.pop()
    if rel in done:
        continue
    done.add(rel)
    if rel.startswith(("/", "..")) or ".." in rel.split("/"):     # only files inside three's addons folder
        raise SystemExit(f"addon fora da pasta do three.js: {rel}")
    s = src / "examples/jsm" / rel
    d = dest / "addons" / rel
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(s, d)
    for imp in re.findall(r"from\s+['\"](\.{1,2}/[^'\"]+)['\"]", s.read_text(encoding="utf-8")):
        todo.append(posixpath.normpath(posixpath.join(posixpath.dirname(rel), imp)))
done = sorted(str(Path(x)).replace("\\", "/") for x in done)
print(f"three.js copiado para {dest} com {len(done)} addon(s): {', '.join(done) or 'nenhum'}")
