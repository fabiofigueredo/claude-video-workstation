"""Cria a pasta de um projeto de vídeo e, depois, lista o que o usuário colocou nela.

  python new_project.py create --dir "D:/Videos/Meu Projeto"     cria as pastas (não apaga nem sobrescreve nada)
  python new_project.py scan   --dir "D:/Videos/Meu Projeto" [--json]
                                    lista os arquivos de Brutos/, Musica/, Graficos/ e Referencias/, com
                                    resolução, fps, duração, HDR e áudio dos vídeos (ffprobe, em paralelo)
  python new_project.py reference --dir "D:/Videos/Meu Projeto" [--json]
                                    analisa cada vídeo de Referencias/: cortes (detecção de cena), duração
                                    média dos planos e uma folha com 12 quadros em work/referencias/, para
                                    o Claude ver ritmo, enquadramento, cor e textos da referência

Só usa a biblioteca padrão do Python.
"""
import argparse, json, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FOLDERS = {
    "Brutos": "vídeos originais da câmera (nunca são alterados; subpastas por câmera ou por dia, se houver várias)",
    "Musica": "trilhas e efeitos sonoros",
    "Graficos": "logo, fontes, imagens da marca, modelos 3D (.glb)",
    "Referencias": "opcional: vídeos ou links de referência, o estilo em que você quer se basear",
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

def color_fix(f):
    """ffmpeg 9 refuses to convert video whose transfer curve is unset ("Unsupported input", error -129), which is
    common in ProRes from stock libraries. Declaring it as bt709 (what an unset SDR file means) lets it through;
    files that do carry a curve, HDR included, are left alone."""
    ff = shutil.which("ffprobe")
    if not ff:
        return ""
    r = subprocess.run([ff, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                        "-of", "csv=p=0", str(f)], capture_output=True, text=True, timeout=60)
    trc = r.stdout.strip().splitlines()[0].strip() if r.stdout.strip() else ""
    return "setparams=color_trc=bt709," if trc in ("", "unknown", "unspecified", "reserved") else ""

def scan(d):
    d = Path(d).expanduser().resolve()
    files = [f for name in ("Brutos", "Musica", "Graficos", "Referencias") if (d / name).is_dir()
             for f in sorted((d / name).rglob("*")) if f.is_file() and not f.name.startswith(".")]
    media = [f for f in files if f.suffix.lower() in VIDEO | AUDIO]
    with ThreadPoolExecutor(8) as ex:
        info = dict(zip(media, ex.map(probe, media)))
    return [{"arquivo": str(f.relative_to(d)), "mb": round(f.stat().st_size / 2**20, 1), **info.get(f, {})}
            for f in files]

def reference(d, scene=0.3):
    """Rhythm and look of each reference video: cut times, mean shot length, a 4x3 contact sheet."""
    d = Path(d).expanduser().resolve()
    ff = shutil.which("ffmpeg")
    files = [f for f in (d / "Referencias").rglob("*") if f.is_file()] if (d / "Referencias").is_dir() else []
    refs = sorted(f for f in files if f.suffix.lower() in VIDEO)
    links = sorted(f for f in files if f.suffix.lower() in (".txt", ".url", ".md"))      # links to online videos
    out_dir = d / "work" / "referencias"
    def one(f):
        info = {"arquivo": str(f.relative_to(d)), **probe(f)}
        if not ff:
            return info
        dur = info.get("duracao_s") or 0
        fix = color_fix(f)
        # small frames are enough to see a cut and make the scan many times faster than full resolution
        r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", str(f), "-an", "-sn", "-vf",
                            f"{fix}scale=320:-2,select='gt(scene,{scene})',showinfo", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        cuts = [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]
        info["cortes"] = len(cuts)
        info["tempos_dos_cortes_s"] = cuts[:60]
        info["plano_medio_s"] = round(dur / (len(cuts) + 1), 2) if dur else None
        if dur:
            out_dir.mkdir(parents=True, exist_ok=True)
            sheet = out_dir / f"{f.stem}_quadros.jpg"
            subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(f), "-an", "-vf",
                            f"{fix}fps=12/{dur},scale=480:-2,format=yuvj420p,tile=4x3:padding=6:color=black", "-frames:v", "1",
                            "-q:v", "3", str(sheet)])
            if sheet.exists():
                info["folha_de_quadros"] = str(sheet)
        return info
    with ThreadPoolExecutor(2) as ex:
        rows = list(ex.map(one, refs))
    return rows, [str(f.relative_to(d)) for f in links]

if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["create", "scan", "reference"])
    p.add_argument("--dir", required=True)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.cmd == "create":
        d, made = create(a.dir)
        print(f"pasta do projeto: {d}")
        for name, what in FOLDERS.items():
            print(f"  {name + '/':10s} {what}{'' if name in made else '  (já existia)'}")
    elif a.cmd == "reference":
        rows, links = reference(a.dir)
        if a.json:
            print(json.dumps({"videos": rows, "links": links}, indent=2, ensure_ascii=False))
        else:
            if not rows and not links:
                print("nenhuma referência em Referencias/")
            for r in rows:
                print(f"  {r['arquivo']}: {r.get('duracao_s')} s, {r.get('cortes', '?')} cortes, "
                      f"plano médio {r.get('plano_medio_s')} s, {r.get('resolucao')} {r.get('fps')} fps")
                if r.get("folha_de_quadros"):
                    print(f"    quadros: {r['folha_de_quadros']}")
            for l in links:
                print(f"  links/anotações: {l}")
    else:
        rows = scan(a.dir)
        if a.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
        elif not rows:
            print("nenhum arquivo em Brutos/, Musica/ ou Graficos/ ainda")
        for r in rows if not a.json else []:
            extra = ", ".join(f"{k} {v}" for k, v in r.items() if k not in ("arquivo",) and v not in (None, False))
            print(f"  {r['arquivo']}  ({extra})")
