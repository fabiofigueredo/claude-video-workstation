"""Cria a pasta de um projeto de vídeo e, depois, lista o que o usuário colocou nela.

  python new_project.py create --dir "D:/Videos/Meu Projeto"     cria as pastas (não apaga nem sobrescreve nada)
  python new_project.py scan   --dir "D:/Videos/Meu Projeto" [--json]
                                    lista os arquivos de Brutos/, Musica/ e Graficos/, com resolução, fps,
                                    duração, HDR e áudio dos vídeos (via ffprobe, vários arquivos em paralelo)

Só usa a biblioteca padrão do Python.
"""
import argparse, json, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FOLDERS = {
    "Brutos": "vídeos originais da câmera (nunca são alterados; subpastas por câmera ou por dia, se houver várias)",
    "Musica": "trilhas e efeitos sonoros",
    "Graficos": "logo, fontes, imagens da marca, modelos 3D (.glb)",
    "work": "uso do Claude: scripts, cortes e renders intermediários",
    "Entregas": "versões finais",
}
VIDEO = {".mp4", ".mov", ".mkv", ".mxf", ".avi", ".m4v", ".mts", ".webm"}
AUDIO = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}

def create(d):
    d = Path(d).expanduser().resolve()
    made = []
    for name in FOLDERS:
        p = d / name
        if not p.exists():
            p.mkdir(parents=True); made.append(name)
    return d, made

def probe(f):
    ff = shutil.which("ffprobe")
    if not ff:
        return {}
    r = subprocess.run([ff, "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,r_frame_rate,color_transfer,sample_rate",
                        "-of", "json", str(f)], capture_output=True, text=True, timeout=60,
                       encoding="utf-8", errors="replace")
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return {"erro": "ffprobe não leu o arquivo"}
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    out = {"duracao_s": round(float(j.get("format", {}).get("duration", 0) or 0), 1), "audio": bool(a)}
    if v:
        num, _, den = (v.get("r_frame_rate") or "0/1").partition("/")
        out.update({"resolucao": f"{v.get('width')}x{v.get('height')}",
                    "fps": round(float(num) / float(den or 1), 2) if float(den or 1) else None,
                    "hdr": {"arib-std-b67": "HLG", "smpte2084": "PQ"}.get(v.get("color_transfer"))})
    return out

def scan(d):
    d = Path(d).expanduser().resolve()
    files = [f for name in ("Brutos", "Musica", "Graficos") if (d / name).is_dir()
             for f in sorted((d / name).rglob("*")) if f.is_file() and not f.name.startswith(".")]
    media = [f for f in files if f.suffix.lower() in VIDEO | AUDIO]
    with ThreadPoolExecutor(8) as ex:
        info = dict(zip(media, ex.map(probe, media)))
    return [{"arquivo": str(f.relative_to(d)), "mb": round(f.stat().st_size / 2**20, 1), **info.get(f, {})}
            for f in files]

if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["create", "scan"])
    p.add_argument("--dir", required=True)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.cmd == "create":
        d, made = create(a.dir)
        print(f"pasta do projeto: {d}")
        for name, what in FOLDERS.items():
            print(f"  {name + '/':10s} {what}{'' if name in made else '  (já existia)'}")
    else:
        rows = scan(a.dir)
        if a.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        elif not rows:
            print("nenhum arquivo em Brutos/, Musica/ ou Graficos/ ainda")
        for r in rows if not a.json else []:
            extra = ", ".join(f"{k} {v}" for k, v in r.items() if k not in ("arquivo",) and v not in (None, False))
            print(f"  {r['arquivo']}  ({extra})")
