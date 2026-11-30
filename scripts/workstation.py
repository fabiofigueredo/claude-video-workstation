"""Acha, cria e registra a pasta da estação de vídeo (a "raiz": ferramentas de IA, modelos, caches, three.js).

  python workstation.py find [--json]          procura uma estação já instalada nesta máquina
  python workstation.py register --root D:/ClaudeVideo [--force]
                                               cria a pasta (se faltar) e a registra como a estação desta máquina

Onde procura, nesta ordem:
  1. a variável de ambiente CVW_ROOT;
  2. o registro ~/.claude/claude-video-workstation.json (gravado por `register` e pelo setup_ai_stack.py);
  3. as pastas do primeiro nível de cada disco e da pasta do usuário que tenham um stack.json desta skill.
Assim, numa segunda execução a skill reaproveita o que já foi baixado em vez de baixar tudo de novo.

Só lê, exceto `register`. Só usa a biblioteca padrão do Python.
"""
import argparse, json, os, shutil, string, sys, time
from pathlib import Path

HOME = Path.home()
CLAUDE = HOME / ".claude"
REGISTRY = CLAUDE / "claude-video-workstation.json"
DEFAULT_NAME = "ClaudeVideo"
WIN = os.name == "nt"

def load_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

def is_station(d):
    """A folder made by this skill: it has a stack.json with our keys."""
    s = load_json(Path(d) / "stack.json")
    return isinstance(s, dict) and ("steps" in s or "python_video" in s)

def drives():
    if WIN:
        return [Path(f"{c}:/") for c in string.ascii_uppercase if os.path.exists(f"{c}:/")]
    # macOS / Linux: the home folder (the system disk's root is not writable on macOS) plus mounted data disks;
    # /Volumes/Macintosh HD is only a link back to "/", so volumes that resolve to "/" are left out
    out = [HOME]
    for base in ("/mnt", "/media", "/Volumes"):
        if os.path.isdir(base):
            for p in Path(base).iterdir():
                try:
                    if p.is_dir() and str(p.resolve()) != "/" and os.access(p, os.W_OK):
                        out.append(p)
                except OSError:
                    pass
    return out

def free_gb(p):
    try:
        target = (Path(p).anchor or "/") if WIN else p          # on macOS/Linux each mount has its own free space
        return round(shutil.disk_usage(target).free / 2**30, 1)
    except OSError:
        return None

def candidates():
    seen, out = set(), []
    def add(p, how):
        if not p:
            return
        try:
            key = str(Path(p).resolve()).lower() if WIN else str(Path(p).resolve())
        except OSError:
            return
        if key not in seen:
            seen.add(key); out.append((Path(p), how))
    add(os.environ.get("CVW_ROOT"), "variável CVW_ROOT")
    reg = load_json(REGISTRY) or {}
    add(reg.get("default"), "registro")
    for r in reg.get("roots", []):
        add(r.get("path"), "registro")
    # cheap scan: only the first level of each disk and of the home folder (no recursive walk)
    for base in drives() + [HOME]:
        try:
            for d in base.iterdir():
                if d.is_dir() and not d.name.startswith(("$", ".")) and (d / "stack.json").is_file():
                    add(d, "encontrada no disco")
        except OSError:
            continue
    return out

def installed(root):
    """What is really in the folder (the stack.json of older versions may list only the last run)."""
    has = lambda rel: (root / rel).exists()
    pin = root / "pin.txt"
    found = {
        "torch": pin.exists() and "torch" in pin.read_text(errors="ignore"),
        "whisperx": has("whisperX/.git"),
        "sam2": has("sam2/checkpoints/sam2.1_hiera_base_plus.pt"),
        "cutie": has("Cutie/weights/cutie-base-mega.pth"),
        "depth": has("Depth-Anything-V2/checkpoints/depth_anything_v2_vits.pth"),
        "ben2": has("BEN2/BEN2_Base.pth"),
        "opencv": has("venv-video"),
        "yunet": any((root / "models").glob("face_detection_yunet_*.onnx")) if has("models") else False,
        "mediapipe": has("venv-mediapipe") and has("models/blaze_face_short_range.tflite"),
        "threejs": has("motion/node_modules/three/package.json"),
        "tts": has("venv-tts/Scripts/python.exe" if WIN else "venv-tts/bin/python"),
    }
    return [k for k, v in found.items() if v]

def describe(root, how):
    s = load_json(root / "stack.json") or {}
    py = root / "venv-video" / ("Scripts/python.exe" if WIN else "bin/python")
    mp = root / "venv-mediapipe" / ("Scripts/python.exe" if WIN else "bin/python")
    return {
        "path": str(root), "como": how, "existe": root.is_dir(), "valida": is_station(root),
        "componentes": installed(root) if root.is_dir() else [], "python_video": str(py) if py.exists() else None,
        "python_mediapipe": str(mp) if mp.exists() else None,
        "threejs": (root / "motion/node_modules/three").is_dir(),
        "modelos_de_fala": s.get("speech_models"), "gpu": s.get("gpu"),
        "livre_gb": free_gb(root) if root.exists() else None,
        "atualizada": time.strftime("%Y-%m-%d", time.localtime((root / "stack.json").stat().st_mtime))
                      if (root / "stack.json").exists() else None,
    }

def claude_side():
    plug = load_json(CLAUDE / "plugins/installed_plugins.json") or {}
    return {
        # the ffmpeg-skill repo ships ffmpeg.md; Claude Code needs a SKILL.md next to it (see SKILL.md, step 1)
        "skill_ffmpeg": (CLAUDE / "skills/ffmpeg/SKILL.md").exists(),
        "plugin_hyperframes": any(k.startswith("hyperframes@") for k in plug.get("plugins", {})),
    }

def suggest():
    """A data disk with the most free space (not the system disk when there is another), plus a plain name."""
    ds = [d for d in drives() if free_gb(d) and not path_problems(d)]
    sysd = Path(os.environ.get("SystemDrive", "C:") + "/") if WIN else HOME
    others = [d for d in ds if str(d).lower() != str(sysd).lower()] or ds
    best = max(others, key=lambda d: free_gb(d) or 0) if others else HOME
    return {"path": (Path(best) / DEFAULT_NAME).as_posix(), "livre_gb": free_gb(best)}

def path_problems(p):
    s = str(p)
    probs = []
    if " " in s:
        probs.append("tem espaço")
    if not s.isascii():
        probs.append("tem acento ou caractere especial")
    return probs

def cmd_find(a):
    found = [describe(p, how) for p, how in candidates()]
    valid = [f for f in found if f["existe"] and f["valida"]]
    reg = load_json(REGISTRY) or {}
    pick = next((f for f in valid if reg.get("default") and Path(f["path"]) == Path(reg["default"])), None) \
        or (max(valid, key=lambda f: (len(f["componentes"]), f["atualizada"] or "")) if valid else None)
    out = {"estacao": pick, "outras": [f for f in valid if f is not pick],
           "registro_quebrado": [f["path"] for f in found if f["como"] == "registro" and not f["existe"]],
           "claude": claude_side(), "sugestao_nova": suggest(), "registro": str(REGISTRY)}
    if a.json:
        print(json.dumps(out, indent=2, ensure_ascii=False)); return
    if pick:
        print(f"estação encontrada: {pick['path']} ({pick['como']}, atualizada em {pick['atualizada']})")
        print(f"  componentes: {', '.join(pick['componentes']) or 'nenhum ainda'}")
        print(f"  livre no disco: {pick['livre_gb']} GB")
        for o in out["outras"]:
            print(f"  outra estação: {o['path']} ({', '.join(o['componentes']) or 'vazia'})")
    else:
        print(f"nenhuma estação instalada; sugestão: {out['sugestao_nova']['path']} "
              f"({out['sugestao_nova']['livre_gb']} GB livres)")
    for k, v in out["claude"].items():
        print(f"  {'ok ' if v else '-- '} {k}")

def register(root, force=False):
    root = Path(root).expanduser().resolve()
    probs = path_problems(root)
    if probs and not force:
        sys.exit(f"o caminho {root} {' e '.join(probs)}; vários modelos de IA quebram assim. "
                 "Escolha outro (ex.: D:/ClaudeVideo) ou use --force.")
    root.mkdir(parents=True, exist_ok=True)
    stack = root / "stack.json"
    if not stack.exists():
        stack.write_text(json.dumps({"root": str(root), "steps": [], "created": time.strftime("%Y-%m-%d")},
                                    indent=2, ensure_ascii=False), encoding="utf-8")
    CLAUDE.mkdir(parents=True, exist_ok=True)
    reg = load_json(REGISTRY) or {}
    roots = [r for r in reg.get("roots", []) if Path(r.get("path", "")) != root]
    roots.insert(0, {"path": str(root), "last_used": time.strftime("%Y-%m-%d")})
    reg.update({"default": str(root), "roots": roots})
    tmp = REGISTRY.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(REGISTRY)                       # atomic: a crash never leaves a half-written registry
    return root

def cmd_register(a):
    root = register(a.root, a.force)
    print(f"estação registrada: {root}")
    print(f"  registro: {REGISTRY}")

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find"); f.add_argument("--json", action="store_true")
    r = sub.add_parser("register"); r.add_argument("--root", required=True); r.add_argument("--force", action="store_true")
    a = p.parse_args()
    {"find": cmd_find, "register": cmd_register}[a.cmd](a)
