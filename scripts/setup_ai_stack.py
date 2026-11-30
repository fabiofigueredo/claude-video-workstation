"""Instala a pilha de IA para edição de vídeo (Windows / Linux / macOS; GPU NVIDIA ou chip Apple, opcional).

Componentes (cada um pode ser escolhido com --only / --skip):
  torch      PyTorch + torchvision + torchaudio, build CUDA certo para a GPU NVIDIA, MPS no Mac com chip Apple, ou CPU
  whisperx   transcrição com tempo por palavra (WhisperX, inclui faster-whisper) + modelo de fala do idioma
  sam2       segmentação por prompt (SAM 2.1, checkpoint base_plus)
  cutie      propagação de máscara em vídeo (Cutie, pesos base-mega)
  depth      profundidade monocular (Depth Anything V2 small)
  ben2       recorte de fundo / matting (BEN2 base)
  opencv     opencv-python 5.x completo (com FaceDetectorYN) no lugar do headless
  yunet      detector de rosto YuNet (onnx do opencv_zoo)
  mediapipe  MediaPipe em ambiente separado + modelos de rosto
  threejs    three.js para motion 3D nas animações do HyperFrames (via npm, precisa de Node)
  tts        locução local (Kokoro, via kokoro-onnx) em ambiente separado, usada por `hyperframes tts`

Uso:
  python setup_ai_stack.py --root D:/IA                 # tudo
  python setup_ai_stack.py --root D:/IA --dry-run       # só mostra o que faria
  python setup_ai_stack.py --root D:/IA --only sam2,cutie
  python setup_ai_stack.py --root D:/IA --cuda cu126    # força o build do torch (cu126 | cu128 | cpu | mps)
  python setup_ai_stack.py --root D:/IA --only whisperx --whisper-model large-v3 --lang en

Para ser rápido:
  - Os pacotes são instalados com o uv (baixa em paralelo, resolve dependências em segundos). Se o uv falhar
    num passo, o mesmo passo é refeito com o pip. --installer pip desliga o uv.
  - Os pesos dos modelos começam a baixar logo no início, em paralelo com a instalação dos pacotes, com várias
    conexões por arquivo (aria2c se estiver instalado; senão, downloader próprio por faixas).
  - Pacotes ficam em <root>/cache (uv e pip) e pesos em <root>/downloads. Rodar de novo, criar outro ambiente ou
    montar outra máquina (copiando essas duas pastas) praticamente não usa a internet. --cache-dir muda o lugar.
  - O modelo de fala do WhisperX (e o de alinhamento do idioma) é baixado na instalação, não na primeira edição.

Pode ser rodado de novo: cada passo pula o que já está pronto. Ao final grava <root>/stack.json com as versões.
Só usa a biblioteca padrão do Python, então roda com qualquer Python 3.10+.
"""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WIN = platform.system() == "Windows"
MAC = platform.system() == "Darwin"
APPLE_SILICON = MAC and platform.machine() == "arm64"
UA = {"User-Agent": "claude-video-workstation"}
TORCH = {"torch": "2.8.0", "torchvision": "0.23.0", "torchaudio": "2.8.0"}
# each repository is fetched at a fixed commit (tested together), not at whatever its main branch has today
REPOS = {
    "whisperx": ("https://github.com/m-bain/whisperX.git", "8d8e43bf3698dd1df4b011c0f1a8dd1d468ae365"),
    "sam2": ("https://github.com/facebookresearch/sam2.git", "2b90b9f5ceec907a1c18123530e92e794ad901a4"),
    "cutie": ("https://github.com/hkchengrex/Cutie.git", "ec5cdd4cf16f75c73ad785a2f96fb97dbad4125a"),
    "depth": ("https://github.com/DepthAnything/Depth-Anything-V2.git", "a561b849ebae10a6f5ef49e26c83cbbcd36c71bf"),
    "ben2": ("https://github.com/PramaLLC/BEN2.git", "2c99a5da477b5523585bfa5c893888a6e818a8f6"),
}
DIRS = {"whisperx": "whisperX", "sam2": "sam2", "cutie": "Cutie", "depth": "Depth-Anything-V2", "ben2": "BEN2"}
# (url, place inside the root, sha256, bytes): every weight file is checked before it is used
MODELS = {
    "sam2": [("https://dl.fbaipublicfiles.com/segment_anything_2/092824/sam2.1_hiera_base_plus.pt",
              "sam2/checkpoints/sam2.1_hiera_base_plus.pt",
              "a2345aede8715ab1d5d31b4a509fb160c5a4af1970f199d9054ccfb746c004c5", 323606802)],
    "cutie": [("https://github.com/hkchengrex/Cutie/releases/download/v1.0/cutie-base-mega.pth",
               "Cutie/weights/cutie-base-mega.pth",
               "9c05402ee36d3a356fb72715d263ba7e1ea06ad3bada48c1306491792da43023", 140443788),
              ("https://github.com/hkchengrex/Cutie/releases/download/v1.0/coco_lvis_h18_itermask.pth",
               "Cutie/weights/coco_lvis_h18_itermask.pth",
               "5f69cfce354d1507e3850bfc39ee7057c8dd27b6a4910d1d2dc724916b9ee32b", 40700707)],
    "depth": [("https://huggingface.co/depth-anything/Depth-Anything-V2-Small/resolve/main/depth_anything_v2_vits.pth",
               "Depth-Anything-V2/checkpoints/depth_anything_v2_vits.pth",
               "715fade13be8f229f8a70cc02066f656f2423a59effd0579197bbf57860e1378", 99218434)],
    "ben2": [("https://huggingface.co/PramaLLC/BEN2/resolve/main/BEN2_Base.pth", "BEN2/BEN2_Base.pth",
              "926144a876bda06f125555b4f5a239ece89dc6eb838a863700ca9bf192161a1c", 1134584206)],
    "yunet": [("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/"
               "face_detection_yunet_2026may.onnx", "models/face_detection_yunet_2026may.onnx",
               "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0", 229738)],
    "mediapipe": [("https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/"
                   "blaze_face_short_range.tflite", "models/blaze_face_short_range.tflite",
                   "b4578f35940bf5a1a655214a1cce5cab13eba73c1297cd78e1a04c2380b0152f", 229746),
                  ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/"
                   "face_landmarker.task", "models/face_landmarker.task",
                   "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff", 3758596)],
}
# Cutie's own requirements minus netifaces (needs a C compiler on Windows and is only used by its training code)
CUTIE_REQS = ["cython", "gitpython>=3.1", "thinplate@git+https://github.com/cheind/py-thin-plate-spline@f6995795397118b7d0ac01aecd3f39ffbfad9dee", "hickle>=5.0",
              "tensorboard>=2.11", "numpy>=1.21", "Pillow>=9.5", "scipy>=1.7", "pycocotools>=2.0.7", "tqdm>=4.66.1",
              "gdown>=4.7.1", "einops>=0.6", "hydra-core>=1.3.2", "charset-normalizer>=3.1.0", "easydict", "av>=0.5.2",
              "requests"]
ORDER = ["torch", "whisperx", "sam2", "cutie", "depth", "ben2", "opencv", "yunet", "mediapipe", "threejs", "tts"]
# tested together: kokoro-onnx brings onnxruntime and espeak-ng (no system install needed)
TTS_PACKAGES = ["kokoro-onnx==0.6.1", "soundfile==0.14.0"]
THREE_VERSION = "0.187.0"
# one line per step, printed before it runs, so the person installing knows what each piece is for
DESC = {
    "torch": "PyTorch: o motor que roda os modelos de IA na placa de vídeo (ou na GPU do chip Apple)",
    "whisperx": "WhisperX: transcreve a fala com o tempo de cada palavra (legendas, cortes pela fala)",
    "sam2": "SAM 2.1: recorta uma pessoa ou objeto a partir de um clique ou do rosto detectado",
    "cutie": "Cutie: segue o recorte pelo vídeo inteiro, quadro a quadro, sem tremer",
    "depth": "Depth Anything V2: mede a distância de cada ponto (desfoque de fundo realista)",
    "ben2": "BEN2: recorte de fundo de alta precisão em fotos e quadros parados",
    "opencv": "OpenCV: leitura de quadros e detecção de rostos (versão completa)",
    "yunet": "YuNet: detector de rostos rápido, ponto de partida dos recortes e enquadramentos",
    "mediapipe": "MediaPipe: pontos do rosto para reenquadrar em vertical seguindo quem fala",
    "threejs": "three.js: motion 3D (logos e textos em relevo, partículas, produtos, câmera voando) dentro do HyperFrames",
    "tts": "Kokoro: locução gerada no próprio computador, em português e outros idiomas, sem conta nem internet",
}
NEEDS_TORCH = {"whisperx", "sam2", "cutie", "depth", "ben2"}
NEEDS_OPENCV = {"sam2", "cutie", "depth", "ben2", "yunet"}
SEGMENT_MIN = 32 << 20          # files above this are split into ranges and fetched over several connections
LOCK = threading.Lock()

def say(msg):
    with LOCK:
        print(msg, flush=True)

# ---------- downloads (run in background threads while the packages install) ----------
def _get(url, dst, start=0, end=None):
    """Append bytes [start+len(dst), end] of url to dst, resuming after dropped connections."""
    want = None if end is None else end - start + 1
    for attempt in range(10):
        have = dst.stat().st_size if dst.exists() else 0
        if want is not None and have >= want:
            return
        rng = f"bytes={start + have}-" + ("" if end is None else str(end))
        req = urllib.request.Request(url, headers={**UA, "Range": rng})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                if have and r.status != 206:      # server ignored the range: start this piece over
                    have = 0
                with open(dst, "ab" if have else "wb") as f:
                    shutil.copyfileobj(r, f, 1 << 20)
            if want is None:
                return
        except Exception as ex:                   # noqa: BLE001 - network errors of any kind are retried
            say(f"    {dst.name}: tentativa {attempt + 1} falhou ({ex}); retomando")
            time.sleep(min(30, 2 ** attempt))
    if want is not None and (not dst.exists() or dst.stat().st_size < want):
        raise RuntimeError(f"não consegui baixar {url}")

def _size(url):
    """Total size if the server accepts byte ranges, else None."""
    try:
        req = urllib.request.Request(url, headers={**UA, "Range": "bytes=0-0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            if r.status == 206 and "/" in (r.headers.get("Content-Range") or ""):
                return int(r.headers["Content-Range"].rsplit("/", 1)[1])
    except Exception:                             # noqa: BLE001 - fall back to a single stream
        pass
    return None

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()

def ready(p, size):
    """Already in place: right size (cheap check; the hash was checked when it was downloaded)."""
    return p.exists() and p.stat().st_size == size

def download(url, dst, conns, digest, size):
    if ready(dst, size):
        return "já estava baixado"
    if dst.exists():                              # wrong size: an old or broken copy
        dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    t = time.time()
    aria = shutil.which("aria2c")
    if aria:
        r = subprocess.run([aria, "-q", "-c", "-x", str(conns), "-s", str(conns), "-k", "4M", "--max-tries=10",
                            "--retry-wait=3", "-d", str(dst.parent), "-o", dst.name, url])
        if r.returncode:
            raise RuntimeError(f"aria2c falhou ({r.returncode}) em {url}")
    else:
        total = _size(url)
        if total and total > SEGMENT_MIN and conns > 1:
            step = -(-total // conns)
            parts = [(dst.with_name(f"{dst.name}.part{i}"), i * step, min(total, (i + 1) * step) - 1)
                     for i in range(conns) if i * step < total]
            with ThreadPoolExecutor(len(parts)) as ex:
                list(ex.map(lambda p: _get(url, *p), parts))
            tmp = dst.with_name(dst.name + ".part")
            with open(tmp, "wb") as out:
                for p, _, _ in parts:
                    with open(p, "rb") as f:
                        shutil.copyfileobj(f, out, 1 << 22)
            if tmp.stat().st_size != total:
                raise RuntimeError(f"{dst.name}: tamanho errado depois de juntar as partes")
            tmp.replace(dst)
            for p, _, _ in parts:
                p.unlink()
        else:
            tmp = dst.with_name(dst.name + ".part")
            _get(url, tmp)
            tmp.replace(dst)
    got = sha256(dst)
    if got != digest:                             # corrupted or tampered file: never leave it where code loads it
        dst.unlink()
        raise RuntimeError(f"{dst.name}: conteúdo diferente do esperado (sha256 {got[:12]}…); apaguei, rode de novo")
    mb = dst.stat().st_size / 2**20
    dt = max(0.1, time.time() - t)
    return f"{mb:.0f} MB em {dt:.0f}s ({mb / dt:.1f} MB/s)"

class Setup:
    def __init__(self, a):
        self.root, self.dry, self.a = Path(a.root).resolve(), a.dry_run, a
        self.venv = self.root / "venv-video"
        self.mpvenv = self.root / "venv-mediapipe"
        self.ttsvenv = self.root / "venv-tts"
        self.py = self.venv / ("Scripts/python.exe" if WIN else "bin/python")
        self.mppy = self.mpvenv / ("Scripts/python.exe" if WIN else "bin/python")
        self.ttspy = self.ttsvenv / ("Scripts/python.exe" if WIN else "bin/python")
        self.pin = self.root / "pin.txt"
        self.store = self.root / "downloads"     # one copy of every weight file; hard-linked into each repo folder
        self.cache = Path(a.cache_dir).resolve() if a.cache_dir else self.root / "cache"
        self.uv = None
        self.pool = None
        self.jobs = {}
        self.done = []
        self.speech = None

    # ---------- helpers ----------
    def run(self, cmd, cwd=None, env=None, check=True):
        shown = " ".join(str(c) for c in cmd)
        say(f"  $ {shown}" + (f"   (em {cwd})" if cwd else ""))
        if self.dry:
            return True
        e = dict(os.environ, **(env or {}))
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=e)
        if r.returncode and check:
            sys.exit(f"falhou ({r.returncode}): {shown}")
        return r.returncode == 0

    def find_uv(self, py):
        """uv on PATH, or installed (a ~15 MB wheel) into the venv being filled; it then serves both venvs."""
        if self.a.installer == "pip":
            return None
        if self.uv:
            return self.uv
        exe = "Scripts/uv.exe" if WIN else "bin/uv"
        found = shutil.which("uv") or next((str(v / exe) for v in (self.venv, self.mpvenv, self.ttsvenv) if (v / exe).exists()), None)
        if not found:
            local = Path(py).parent.parent / exe
            if Path(py).exists():
                self.run([py, "-m", "pip", "install", "-q", "uv"], check=False)
            if local.exists() or self.dry:
                found = str(local)
        self.uv = found
        return self.uv

    def pip(self, *args, py=None, pin=True, env=None):
        """Install with uv (parallel downloads, fast resolver); if uv fails, redo the same call with pip."""
        py = py or self.py
        extra = ["-c", self.pin] if pin and (self.pin.exists() or self.dry) else []
        uv = self.find_uv(py)
        if uv:
            if self.run([uv, "pip", "install", "--python", py, *args, *extra], env=env, check=False):
                return
            say("  uv falhou neste passo; repetindo com o pip")
        self.run([py, "-m", "pip", "install", "--resume-retries", "10", *args, *extra], env=env)

    def clone(self, key):
        """Shallow fetch of the pinned commit only (one commit, no history)."""
        url, rev = REPOS[key]
        d = self.root / DIRS[key]
        if (d / ".git").exists():
            head = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
            say(f"  {d.name} já baixado" + ("" if head == rev else f" (versão {head[:7]}, a testada é {rev[:7]})"))
            return d
        self.run(["git", "init", "-q", d])
        self.run(["git", "-C", d, "remote", "add", "origin", url])
        self.run(["git", "-C", d, "fetch", "-q", "--depth", "1", "origin", rev])
        self.run(["git", "-C", d, "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"])
        return d

    def start_downloads(self, keys):
        """Queue every weight file of the plan now, so they download while the packages install."""
        todo = [(k, m) for k in keys for m in MODELS.get(k, []) if not ready(self.root / m[1], m[3])]
        if not todo:
            return
        say(f"downloads em paralelo: {', '.join(Path(m[1]).name for _, m in todo)}")
        if self.dry:
            return
        self.store.mkdir(parents=True, exist_ok=True)
        self.pool = ThreadPoolExecutor(max_workers=3)
        for k, (url, rel, digest, size) in todo:
            name = Path(rel).name
            def job(url=url, name=name, digest=digest, size=size):
                msg = download(url, self.store / name, self.a.connections, digest, size)
                say(f"  [download] {name}: {msg}")
            self.jobs.setdefault(k, []).append(self.pool.submit(job))

    def fetch(self, key):
        """Wait for this component's weights and put them where its code expects them."""
        for f in self.jobs.pop(key, []):
            try:
                f.result()
            except Exception as ex:               # noqa: BLE001
                sys.exit(f"download falhou: {ex}")
        for url, rel, digest, size in MODELS[key]:
            dst = self.root / rel
            if ready(dst, size):
                say(f"  {dst.name} pronto")
                continue
            if self.dry:
                say(f"  {dst.name} <- {url}")
                continue
            src = self.store / dst.name
            if not ready(src, size):              # no background job (e.g. it failed earlier): fetch it now
                say(f"  [download] {dst.name}: {download(url, src, self.a.connections, digest, size)}")
            if dst.exists():                      # wrong size: an old or broken copy
                dst.unlink()
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(src, dst)                 # same drive: no extra disk space
            except OSError:
                shutil.copy2(src, dst)
            say(f"  {dst.name} pronto")

    # ---------- steps ----------
    def apple(self):
        """Chip name on a Mac with Apple silicon (its GPU runs PyTorch through MPS), else None"""
        if not APPLE_SILICON:
            return None
        out = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
        return out or "Apple silicon"

    def gpu(self):
        """(name, compute capability) of the first NVIDIA GPU, or None"""
        if MAC:                                  # no NVIDIA driver on current Macs
            return None
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,compute_cap", "--format=csv,noheader"],
                                 capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
            name, cap = [x.strip() for x in out[0].split(",")]
            return name, float(cap)
        except Exception:                        # noqa: BLE001 - no driver / no GPU
            return None

    def ensure_venv(self):
        """The video venv; created here so light plans (opencv/yunet) do not need the 2.9 GB torch."""
        if not self.py.exists():
            self.run([self.a.python, "-m", "venv", self.venv])
            self.run([self.py, "-m", "pip", "install", "-q", "--upgrade", "pip"])   # --resume-retries needs pip 25+

    def step_torch(self):
        if MAC and not APPLE_SILICON:
            sys.exit("o PyTorch não tem mais versão para Mac com processador Intel; os itens de IA com torch "
                     "(whisperx, sam2, cutie, depth, ben2) não rodam nesta máquina. yunet, mediapipe e threejs funcionam.")
        g, chip = self.gpu(), self.apple()
        flavor = self.a.cuda
        if flavor == "auto":
            # torch 2.8 cu128 wheels dropped Pascal (GTX 10xx, sm_61) and older; cu126 still ships them
            flavor = "mps" if chip else "cpu" if g is None else ("cu126" if g[1] < 7.0 else "cu128")
        where = (f"{chip} (GPU do chip via MPS)" if chip else
                 g[0] + " (sm_" + str(g[1]).replace(".", "") + ")" if g else "nenhuma NVIDIA")
        say(f"  GPU: {where} -> torch {flavor}")
        self.ensure_venv()
        # on macOS the regular PyPI wheels already carry the MPS (Metal) backend; there is no separate index
        suffix = "" if flavor in ("cpu", "mps") else f"+{flavor}"
        pins = "\n".join(f"{k}=={v}{suffix}" for k, v in TORCH.items()) + "\n"
        if not self.dry:
            self.pin.write_text(pins)
        index = [] if MAC else ["--index-url", f"https://download.pytorch.org/whl/{'cpu' if flavor == 'mps' else flavor}"]
        # setuptools stays in the venv so SAM2 can be built without an isolated build env
        # (the PyTorch index has setuptools but not wheel; wheel comes from PyPI in step_sam2)
        self.pip(*[f"{k}=={v}" for k, v in TORCH.items()], "setuptools", *index, pin=False)

    def step_whisperx(self):
        d = self.clone("whisperx")
        self.pip("-e", d)

    def step_sam2(self):
        d = self.clone("sam2")
        # SAM2's build needs torch; with build isolation pip/uv would download a second, CPU-only torch just to
        # build it. Building against the venv's torch avoids that. The optional CUDA extension needs nvcc + MSVC;
        # SAM2 works without it.
        self.pip("setuptools", "wheel")
        self.pip("--no-build-isolation", "-e", d, env={"SAM2_BUILD_CUDA": "0", "SAM2_BUILD_ALLOW_ERRORS": "1"})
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
        self.ensure_venv()
        # several packages pull opencv-python-headless, which has no GUI and shadows the full build
        self.run([self.py, "-m", "pip", "uninstall", "-y", "opencv-python-headless", "opencv-contrib-python-headless"])
        self.pip("numpy")                         # opencv goes in with --no-deps; numpy is its only runtime need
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

    def step_tts(self):
        # own small venv: HyperFrames' `tts` command runs this Python (HYPERFRAMES_PYTHON) for Kokoro; keeping it apart
        # means its onnxruntime and numpy never touch the torch venv's pins
        if not self.ttspy.exists():
            self.run([self.a.python, "-m", "venv", self.ttsvenv])
            self.run([self.ttspy, "-m", "pip", "install", "-q", "--upgrade", "pip"])
        self.pip(*TTS_PACKAGES, py=self.ttspy, pin=False)
        say(f"  para usar: HYPERFRAMES_PYTHON={self.ttspy} antes de `hyperframes tts` "
            "(o modelo Kokoro, ~330 MB, é baixado pelo HyperFrames na primeira locução)")

    def step_threejs(self):
        # vendored per machine; each HyperFrames project copies build/ + the addons it uses into its own lib/three/
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        if not npm and not self.dry:
            sys.exit("npm não encontrado: instale o Node 18+ antes do three.js")
        dst = self.root / "motion"
        pkg = dst / "node_modules/three/package.json"
        if pkg.exists() and json.loads(pkg.read_text(encoding="utf-8")).get("version") == self.a.three:
            say(f"  three.js {self.a.three} já instalado")
            return
        if not self.dry:
            dst.mkdir(parents=True, exist_ok=True)
        self.run([npm or "npm", "install", "--prefix", dst, "--no-audit", "--no-fund", f"three@{self.a.three}"])

    def speech_models(self):
        """Download the speech model and the language's alignment model now, not on the first edit."""
        size, lang = self.a.whisper_model, self.a.lang
        if size == "none":
            return
        say(f"\n== modelos de fala — WhisperX '{size}' e alinhamento de palavras em '{lang}' "
            "(assim a primeira transcrição já começa rápida)")
        code = ("import sys, whisperx\n"
                "whisperx.load_model(sys.argv[1], 'cpu', compute_type='int8', language=sys.argv[2])\n"
                "whisperx.load_align_model(language_code=sys.argv[2], device='cpu')\n"
                "print('  modelos de fala prontos')\n")
        if self.dry:
            say(f"  $ {self.py} -c <carrega whisperx {size} + alinhamento {lang}>")
            return
        # run outside the root (the whisperX/ clone there would shadow the installed package), from a small file
        # so the log shows a readable command instead of the whole snippet
        with tempfile.TemporaryDirectory(prefix="cvw-") as tmp:     # private folder, removed afterwards
            script = Path(tmp) / "modelos_fala.py"
            script.write_text(code, encoding="utf-8")
            ok = self.run([self.py, script, size, lang], cwd=tmp, check=False)
        self.speech = {"model": size, "lang": lang, "ok": ok}
        if not ok:
            say("  aviso: não deu para baixar os modelos de fala agora; eles serão baixados na primeira transcrição")

    def manifest(self):
        if self.dry:
            return
        info = {"root": str(self.root), "python_video": str(self.py), "python_mediapipe": str(self.mppy),
                "python_tts": str(self.ttspy) if self.ttspy.exists() else None,
                "threejs": str(self.root / "motion/node_modules/three") if (self.root / "motion/node_modules/three").exists() else None,
                "gpu": self.gpu() or self.apple(), "steps": self.done, "cache": str(self.cache), "weights": str(self.store)}
        if self.speech:
            info["speech_models"] = self.speech
        old = self.root / "stack.json"
        if old.exists():                          # keep the history of earlier runs (e.g. components added later)
            try:
                prev = json.loads(old.read_text(encoding="utf-8"))
                info["steps"] = [s for s in prev.get("steps", []) if s not in self.done] + self.done
                if "speech_models" in prev and not self.speech:
                    info["speech_models"] = prev["speech_models"]
            except ValueError:
                pass
        if self.py.exists():
            out = subprocess.run([str(self.py), "-m", "pip", "list", "--format=json"], capture_output=True, text=True).stdout
            want = {"torch", "torchvision", "torchaudio", "whisperx", "sam-2", "cutie", "ben2", "opencv-python", "timm",
                    "faster-whisper", "numpy", "hydra-core"}
            info["packages"] = {p["name"]: p["version"] for p in json.loads(out or "[]") if p["name"].lower() in want}
        old.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
        say(f"\nmanifesto: {old}")
        try:                                      # next runs of the skill find this folder instead of reinstalling
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from workstation import register
            register(self.root, force=True)
            say("estação registrada para as próximas execuções")
        except Exception as ex:                   # noqa: BLE001 - the install itself is fine
            say(f"aviso: não consegui registrar a estação ({ex})")

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True, help="pasta onde tudo fica (repos, modelos, venvs)")
    p.add_argument("--only", default="", help="lista separada por vírgula: " + ",".join(ORDER))
    p.add_argument("--skip", default="")
    p.add_argument("--cuda", default="auto", help="auto | cu126 | cu128 | cpu | mps (Mac com chip Apple)")
    p.add_argument("--opencv", default="5.1.0.95", help="versão do opencv-python")
    p.add_argument("--three", default=THREE_VERSION, help="versão do three.js")
    p.add_argument("--python", default=sys.executable, help="Python 3.12 usado para criar os venvs")
    p.add_argument("--installer", default="auto", choices=["auto", "uv", "pip"], help="auto = uv, com o pip de reserva")
    p.add_argument("--cache-dir", default="", help="cache de pacotes (padrão <root>/cache); copie para outra máquina")
    p.add_argument("--connections", type=int, default=8, help="conexões por arquivo grande de pesos")
    p.add_argument("--whisper-model", default="medium", help="modelo de fala baixado na instalação (none = não baixar)")
    p.add_argument("--lang", default="pt", help="idioma da fala do projeto, para o modelo de alinhamento")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    for stream in (sys.stdout, sys.stderr):      # log files and pipes: keep the accents readable
        if not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="replace")
    only = [s for s in a.only.split(",") if s] or ORDER
    skip = set(s for s in a.skip.split(",") if s)
    bad = [s for s in only + list(skip) if s not in ORDER]
    if bad:
        sys.exit(f"componente desconhecido: {bad}")
    s = Setup(a)
    if not s.dry:
        s.root.mkdir(parents=True, exist_ok=True)
        s.cache.mkdir(parents=True, exist_ok=True)
    # package caches inside the root: reinstalls and new venvs reuse them instead of downloading again
    os.environ.setdefault("UV_CACHE_DIR", str(s.cache / "uv"))
    os.environ.setdefault("PIP_CACHE_DIR", str(s.cache / "pip"))
    os.environ.setdefault("UV_HTTP_TIMEOUT", "120")
    sel = [k for k in ORDER if k in only and k not in skip]
    # pull in the base pieces a choice depends on, and say why
    torch_ok = s.pin.exists() and "torch" in s.pin.read_text()
    if set(sel) & NEEDS_TORCH and "torch" not in sel and not torch_ok:
        sel.append("torch"); say("+ torch incluído: cria o ambiente Python de vídeo, base dos itens escolhidos")
    if set(sel) & NEEDS_OPENCV and "opencv" not in sel and "opencv" not in skip:
        sel.append("opencv"); say("+ opencv incluído: os itens escolhidos leem quadros com ele")
    sel = [k for k in ORDER if k in sel]
    say("plano: " + ", ".join(sel))
    say(f"instalador: {'pip' if a.installer == 'pip' else 'uv (pip de reserva)'}; cache: {s.cache}")
    s.start_downloads(sel)
    t0 = time.time()
    for k in sel:
        say(f"\n== {k} — {DESC[k]}")
        getattr(s, f"step_{k}")()
        s.done.append(k)
    if "whisperx" in sel:
        s.speech_models()
    if s.pool:
        s.pool.shutdown(wait=True)
    s.manifest()
    say(f"\npronto em {(time.time() - t0) / 60:.1f} min." if not s.dry else "\n(simulação: nada foi instalado)")

if __name__ == "__main__":
    main()
