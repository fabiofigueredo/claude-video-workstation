"""Diagnóstico rápido do que já existe na máquina antes de instalar (só lê, não muda nada).

  python check_env.py [--root D:/IA] [--need-gb 8] [--json]

Confere: Python 3.12, git, ffmpeg (com libx264 e zscale), Node 18+, GPU NVIDIA, espaço em disco,
plugin HyperFrames e skill ffmpeg do Claude Code, e, se --root for dado, a pilha de IA instalada lá.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys
from pathlib import Path

def sh(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return (r.stdout + r.stderr).strip()
    except Exception:                       # noqa: BLE001 - missing tool
        return None

def py312():
    for cmd in (["py", "-3.12", "--version"], ["python3.12", "--version"], ["python", "--version"]):
        out = sh(cmd)
        if out and "3.12" in out:
            return " ".join(cmd[:-1])
    return None

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root")
    p.add_argument("--json", action="store_true")
    p.add_argument("--need-gb", type=float, help="GB que o plano vai baixar; marca falta de espaço")
    a = p.parse_args()
    home = Path.home() / ".claude"
    r = {}
    r["python312"] = py312()
    r["git"] = (sh(["git", "--version"]) or "") or None
    ff = sh(["ffmpeg", "-hide_banner", "-buildconf"]) or ""
    fv = sh(["ffmpeg", "-version"]) or ""
    r["ffmpeg"] = fv.splitlines()[0] if fv else None
    r["ffmpeg_libx264"] = "--enable-libx264" in ff
    r["ffmpeg_zscale"] = "--enable-libzimg" in ff          # zscale: HLG/HDR -> SDR tonemap of iPhone footage
    nv = sh(["node", "--version"])
    r["node"] = nv
    r["node_ok"] = bool(nv and int(re.sub(r"\D", "", nv.split(".")[0]) or 0) >= 18)
    g = sh(["nvidia-smi", "--query-gpu=name,compute_cap,memory.total,driver_version", "--format=csv,noheader"])
    r["gpu"] = g.splitlines()[0] if g and "failed" not in g.lower() and "not" not in g.lower() else None
    if a.root:
        drive = Path(a.root).anchor or "/"
        free = round(shutil.disk_usage(drive).free / 2**30, 1)
        r["disk_free_gb"] = free
        if a.need_gb:
            # +20% margin: pip and model caches and temporary .part files need room while installing
            r["disk_enough"] = free >= a.need_gb * 1.2
            r["disk_note"] = f"{free} GB livres em {drive}, o plano precisa de ~{a.need_gb} GB (+20% de folga)"
    r["claude_cli"] = shutil.which("claude")
    plug = json.loads((home / "plugins/installed_plugins.json").read_text(encoding="utf-8")) \
        if (home / "plugins/installed_plugins.json").exists() else {"plugins": {}}
    r["plugin_hyperframes"] = any(k.startswith("hyperframes@") for k in plug.get("plugins", {}))
    r["skill_ffmpeg"] = (home / "skills/ffmpeg/SKILL.md").exists()
    if a.root:
        root = Path(a.root)
        def has(pat):
            return bool(glob.glob(str(root / "**" / pat), recursive=True))
        venv = root / "venv-video" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        r["stack"] = {
            "venv_video": venv.exists(),
            "whisperx_repo": (root / "whisperX").exists(),
            "sam2_ckpt": has("sam2.1_hiera_base_plus.pt"),
            "cutie_weights": has("cutie-base-mega.pth"),
            "depth_ckpt": has("depth_anything_v2_vits.pth"),
            "ben2_ckpt": has("BEN2_Base.pth"),
            "yunet_onnx": has("face_detection_yunet_*.onnx"),
            "mediapipe_models": has("blaze_face_short_range.tflite"),
            "venv_mediapipe": (root / "venv-mediapipe").exists(),
        }
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return
    for k, v in r.items():
        if isinstance(v, dict):
            for k2, v2 in v.items():
                print(f"  {'ok ' if v2 else '-- '} {k}.{k2}")
        else:
            print(f"  {'ok ' if v else '-- '} {k}: {v}")

if __name__ == "__main__":
    main()
