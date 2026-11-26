"""Instala a pilha de IA para edição de vídeo (Windows / Linux, GPU NVIDIA opcional).

Componentes (cada um pode ser escolhido com --only / --skip):
  torch      PyTorch + torchvision + torchaudio, build CUDA certo para a GPU (ou CPU)
  whisperx   transcrição com tempo por palavra (WhisperX, inclui faster-whisper)
  sam2       segmentação por prompt (SAM 2.1, checkpoint base_plus)
  cutie      propagação de máscara em vídeo (Cutie, pesos base-mega)
  depth      profundidade monocular (Depth Anything V2 small)
  ben2       recorte de fundo / matting (BEN2 base)
  opencv     opencv-python 5.x completo (com FaceDetectorYN) no lugar do headless
  yunet      detector de rosto YuNet (onnx do opencv_zoo)
  mediapipe  MediaPipe em ambiente separado + modelos de rosto
  threejs    three.js para motion 3D nas animações do HyperFrames (via npm, precisa de Node)

Uso:
  python setup_ai_stack.py --root D:/IA                 # tudo
  python setup_ai_stack.py --root D:/IA --dry-run       # só mostra o que faria
  python setup_ai_stack.py --root D:/IA --only sam2,cutie
  python setup_ai_stack.py --root D:/IA --cuda cu126    # força o build do torch

Pode ser rodado de novo: cada passo pula o que já está pronto. Ao final grava <root>/stack.json com as versões.
Só usa a biblioteca padrão do Python, então roda com qualquer Python 3.10+.
"""
import argparse, json, os, platform, shutil, subprocess, sys, urllib.request
from pathlib import Path

WIN = platform.system() == "Windows"
TORCH = {"torch": "2.8.0", "torchvision": "0.23.0", "torchaudio": "2.8.0"}
REPOS = {
    "whisperx": "https://github.com/m-bain/whisperX.git",
    "sam2": "https://github.com/facebookresearch/sam2.git",
    "cutie": "https://github.com/hkchengrex/Cutie.git",
    "depth": "https://github.com/DepthAnything/Depth-Anything-V2.git",
    "ben2": "https://github.com/PramaLLC/BEN2.git",
}
DIRS = {"whisperx": "whisperX", "sam2": "sam2", "cutie": "Cutie", "depth": "Depth-Anything-V2", "ben2": "BEN2"}
MODELS = {
    "sam2": [("https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_base_plus.pt",
              "sam2/checkpoints/sam2.1_hiera_base_plus.pt")],
    "cutie": [("https://github.com/hkchengrex/Cutie/releases/download/v1.0/cutie-base-mega.pth",
               "Cutie/weights/cutie-base-mega.pth"),
              ("https://github.com/hkchengrex/Cutie/releases/download/v1.0/coco_lvis_h18_itermask.pth",
               "Cutie/weights/coco_lvis_h18_itermask.pth")],
    "depth": [("https://huggingface.co/depth-anything/Depth-Anything-V2-Small/resolve/main/depth_anything_v2_vits.pth",
               "Depth-Anything-V2/checkpoints/depth_anything_v2_vits.pth")],
    "ben2": [("https://huggingface.co/PramaLLC/BEN2/resolve/main/BEN2_Base.pth", "BEN2/BEN2_Base.pth")],
    "yunet": [("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/"
               "face_detection_yunet_2026may.onnx", "models/face_detection_yunet_2026may.onnx")],
    "mediapipe": [("https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/"
                   "blaze_face_short_range.tflite", "models/blaze_face_short_range.tflite"),
                  ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/"
                   "face_landmarker.task", "models/face_landmarker.task")],
}
# Cutie's own requirements minus netifaces (needs a C compiler on Windows and is only used by its training code)
CUTIE_REQS = ["cython", "gitpython>=3.1", "thinplate@git+https://github.com/cheind/py-thin-plate-spline", "hickle>=5.0",
              "tensorboard>=2.11", "numpy>=1.21", "Pillow>=9.5", "scipy>=1.7", "pycocotools>=2.0.7", "tqdm>=4.66.1",
              "gdown>=4.7.1", "einops>=0.6", "hydra-core>=1.3.2", "charset-normalizer>=3.1.0", "easydict", "av>=0.5.2",
              "requests"]
ORDER = ["torch", "whisperx", "sam2", "cutie", "depth", "ben2", "opencv", "yunet", "mediapipe", "threejs"]
THREE_VERSION = "0.187.0"
# one line per step, printed before it runs, so the person installing knows what each piece is for
DESC = {
    "torch": "PyTorch: o motor que roda os modelos de IA na placa de vídeo",
    "whisperx": "WhisperX: transcreve a fala com o tempo de cada palavra (legendas, cortes pela fala)",
    "sam2": "SAM 2.1: recorta uma pessoa ou objeto a partir de um clique ou do rosto detectado",
    "cutie": "Cutie: segue o recorte pelo vídeo inteiro, quadro a quadro, sem tremer",
    "depth": "Depth Anything V2: mede a distância de cada ponto (desfoque de fundo realista)",
    "ben2": "BEN2: recorte de fundo de alta precisão em fotos e quadros parados",
    "opencv": "OpenCV: leitura de quadros e detecção de rostos (versão completa)",
    "yunet": "YuNet: detector de rostos rápido, ponto de partida dos recortes e enquadramentos",
    "mediapipe": "MediaPipe: pontos do rosto para reenquadrar em vertical seguindo quem fala",
    "threejs": "three.js: motion 3D (logos e textos em relevo, partículas, produtos, câmera voando) dentro do HyperFrames",
}
NEEDS_TORCH = {"whisperx", "sam2", "cutie", "depth", "ben2"}
NEEDS_OPENCV = {"sam2", "cutie", "depth", "ben2", "yunet"}

class Setup:
    def __init__(self, a):
        self.root, self.dry, self.a = Path(a.root).resolve(), a.dry_run, a
        self.venv = self.root / "venv-video"
        self.mpvenv = self.root / "venv-mediapipe"
        self.py = self.venv / ("Scripts/python.exe" if WIN else "bin/python")
        self.mppy = self.mpvenv / ("Scripts/python.exe" if WIN else "bin/python")
        self.pin = self.root / "pin.txt"
        self.done = []

    # ---------- helpers ----------
    def run(self, cmd, cwd=None, env=None):
        shown = " ".join(str(c) for c in cmd)
        print(f"  $ {shown}" + (f"   (em {cwd})" if cwd else ""), flush=True)
        if self.dry:
            return
        e = dict(os.environ, **(env or {}))
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=e)
        if r.returncode:
            sys.exit(f"falhou ({r.returncode}): {shown}")

    def pip(self, *args, py=None, pin=True):
        cmd = [py or self.py, "-m", "pip", "install", "--resume-retries", "10", *args]
        if pin and (self.pin.exists() or self.dry):
            cmd += ["-c", self.pin]
        self.run(cmd)

    def clone(self, key):
        d = self.root / DIRS[key]
        if (d / ".git").exists():
            print(f"  {d.name} já clonado")
            return d
        self.run(["git", "clone", "--depth", "1", REPOS[key], d])
        return d

    def fetch(self, key, base=None):
        for url, rel in MODELS[key]:
            dst = (base or self.root) / rel
            if dst.exists() and dst.stat().st_size > 1000:
                print(f"  {dst.name} já baixado")
                continue
            print(f"  baixando {dst.name}")
            if self.dry:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            part = dst.with_suffix(dst.suffix + ".part")
            for attempt in range(8):           # resumes after a dropped connection
                have = part.stat().st_size if part.exists() else 0
                req = urllib.request.Request(url, headers={"User-Agent": "claude-video-workstation", "Range": f"bytes={have}-"})
                try:
                    with urllib.request.urlopen(req, timeout=60) as r, open(part, "ab" if r.status == 206 else "wb") as f:
                        shutil.copyfileobj(r, f, 1 << 20)
                    break
                except Exception as ex:          # noqa: BLE001 - network errors of any kind are retried
                    print(f"    tentativa {attempt + 1} falhou: {ex}")
            else:
                sys.exit(f"não consegui baixar {url}")
            part.replace(dst)

    # ---------- steps ----------
    def gpu(self):
        """(name, compute capability) of the first NVIDIA GPU, or None"""
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,compute_cap", "--format=csv,noheader"],
                                 capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
            name, cap = [x.strip() for x in out[0].split(",")]
            return name, float(cap)
        except Exception:                        # noqa: BLE001 - no driver / no GPU
            return None

    def step_torch(self):
        g = self.gpu()
        flavor = self.a.cuda
        if flavor == "auto":
            # torch 2.8 cu128 wheels dropped Pascal (GTX 10xx, sm_61) and older; cu126 still ships them
            flavor = "cpu" if g is None else ("cu126" if g[1] < 7.0 else "cu128")
        print(f"  GPU: {g[0] + ' (sm_' + str(g[1]).replace('.', '') + ')' if g else 'nenhuma NVIDIA'} -> torch {flavor}")
        if not self.py.exists():
            self.run([self.a.python, "-m", "venv", self.venv])
            self.run([self.py, "-m", "pip", "install", "-q", "--upgrade", "pip"])
        suffix = "" if flavor == "cpu" else f"+{flavor}"
        pins = "\n".join(f"{k}=={v}{suffix}" for k, v in TORCH.items()) + "\n"
        if not self.dry:
            self.pin.write_text(pins)
        self.pip(*[f"{k}=={v}" for k, v in TORCH.items()], "--index-url",
                 f"https://download.pytorch.org/whl/{flavor}", pin=False)

    def step_whisperx(self):
        d = self.clone("whisperx")
        self.pip("-e", d)

    def step_sam2(self):
        d = self.clone("sam2")
        # the optional CUDA extension needs nvcc + MSVC; SAM2 works without it
        self.run([self.py, "-m", "pip", "install", "--resume-retries", "10", "-e", d, "-c", self.pin],
                 env={"SAM2_BUILD_CUDA": "0", "SAM2_BUILD_ALLOW_ERRORS": "1"})
        self.fetch("sam2")

    def step_cutie(self):
        d = self.clone("cutie")
        self.pip(*CUTIE_REQS)
        self.pip("--no-deps", "-e", d)
        self.fetch("cutie")

    def step_depth(self):
        self.clone("depth")
        self.pip("matplotlib")
        self.fetch("depth")

    def step_ben2(self):
        d = self.clone("ben2")
        self.pip("timm", "huggingface_hub", "einops")
        self.pip("--no-deps", "-e", d)
        self.fetch("ben2")

    def step_opencv(self):
        # several packages pull opencv-python-headless, which has no GUI and shadows the full build
        self.run([self.py, "-m", "pip", "uninstall", "-y", "opencv-python-headless", "opencv-contrib-python-headless"])
        self.pip("--force-reinstall", "--no-deps", f"opencv-python=={self.a.opencv}", pin=False)

    def step_yunet(self):
        self.fetch("yunet")

    def step_mediapipe(self):
        # own venv: mediapipe pins its own opencv-contrib, which would fight the torch venv's opencv-python
        if not self.mppy.exists():
            self.run([self.a.python, "-m", "venv", self.mpvenv])
            self.run([self.mppy, "-m", "pip", "install", "-q", "--upgrade", "pip"])   # --resume-retries needs pip 25+
        self.pip("mediapipe", py=self.mppy, pin=False)
        self.fetch("mediapipe")

    def step_threejs(self):
        # vendored per machine; each HyperFrames project copies build/ + the addons it uses into its own lib/three/
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        if not npm and not self.dry:
            sys.exit("npm não encontrado: instale o Node 18+ antes do three.js")
        dst = self.root / "motion"
        pkg = dst / "node_modules/three/package.json"
        if pkg.exists() and json.loads(pkg.read_text(encoding="utf-8")).get("version") == self.a.three:
            print(f"  three.js {self.a.three} já instalado")
            return
        if not self.dry:
            dst.mkdir(parents=True, exist_ok=True)
        self.run([npm or "npm", "install", "--prefix", dst, "--no-audit", "--no-fund", f"three@{self.a.three}"])

    def manifest(self):
        if self.dry:
            return
        info = {"root": str(self.root), "python_video": str(self.py), "python_mediapipe": str(self.mppy),
                "threejs": str(self.root / "motion/node_modules/three") if (self.root / "motion/node_modules/three").exists() else None,
                "gpu": self.gpu(), "steps": self.done}
        if self.py.exists():
            out = subprocess.run([str(self.py), "-m", "pip", "list", "--format=json"], capture_output=True, text=True).stdout
            want = {"torch", "torchvision", "torchaudio", "whisperx", "sam-2", "cutie", "ben2", "opencv-python", "timm",
                    "faster-whisper", "numpy", "hydra-core"}
            info["packages"] = {p["name"]: p["version"] for p in json.loads(out or "[]") if p["name"].lower() in want}
        (self.root / "stack.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nmanifesto: {self.root / 'stack.json'}")

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True, help="pasta onde tudo fica (repos, modelos, venvs)")
    p.add_argument("--only", default="", help="lista separada por vírgula: " + ",".join(ORDER))
    p.add_argument("--skip", default="")
    p.add_argument("--cuda", default="auto", help="auto | cu126 | cu128 | cpu")
    p.add_argument("--opencv", default="5.1.0.95", help="versão do opencv-python")
    p.add_argument("--three", default=THREE_VERSION, help="versão do three.js")
    p.add_argument("--python", default=sys.executable, help="Python 3.12 usado para criar os venvs")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    only = [s for s in a.only.split(",") if s] or ORDER
    skip = set(s for s in a.skip.split(",") if s)
    bad = [s for s in only + list(skip) if s not in ORDER]
    if bad:
        sys.exit(f"componente desconhecido: {bad}")
    s = Setup(a)
    if not s.dry:
        s.root.mkdir(parents=True, exist_ok=True)
    sel = [k for k in ORDER if k in only and k not in skip]
    # pull in the base pieces a choice depends on, and say why
    if (set(sel) & (NEEDS_TORCH | {"opencv", "yunet"})) and "torch" not in sel and not s.py.exists():
        sel.append("torch"); print("+ torch incluído: cria o ambiente Python de vídeo, base dos itens escolhidos")
    if set(sel) & NEEDS_OPENCV and "opencv" not in sel and "opencv" not in skip:
        sel.append("opencv"); print("+ opencv incluído: os itens escolhidos leem quadros com ele")
    sel = [k for k in ORDER if k in sel]
    print("plano: " + ", ".join(sel))
    for k in sel:
        print(f"\n== {k} — {DESC[k]}", flush=True)
        getattr(s, f"step_{k}")()
        s.done.append(k)
    s.manifest()
    print("\npronto." if not s.dry else "\n(simulação: nada foi instalado)")

if __name__ == "__main__":
    main()
