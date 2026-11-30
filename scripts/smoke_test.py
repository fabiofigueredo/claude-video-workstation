"""Confere se a pilha de IA funciona: importa cada componente e roda uma inferência mínima na GPU (ou CPU).

Rode com o Python do venv de vídeo e aponte para a pasta raiz usada na instalação:
  <root>/venv-video/Scripts/python smoke_test.py --root <root>          (Windows)
  <root>/venv-video/bin/python     smoke_test.py --root <root>          (Linux e macOS)
three.js usa o Node, então pode ser testado com qualquer Python:  python smoke_test.py --root <root> --only threejs
MediaPipe fica em outro venv:  <root>/venv-mediapipe/.../python smoke_test.py --root <root> --only mediapipe
A locução (Kokoro) também:      <root>/venv-tts/.../python smoke_test.py --root <root> --only tts

Não rode de dentro da pasta raiz: a pasta sam2/ ali faz sombra no pacote sam2 instalado.
Os modelos rodam onde a máquina permite: GPU NVIDIA (cuda), GPU do chip Apple (mps) ou CPU (veja cvw_device.py).
Imprime uma linha OK/FALHOU por componente e sai com código 1 se algo falhar.
"""
import argparse, fnmatch, os, sys, time, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cvw_device import device, describe, empty_cache, load_cutie   # noqa: E402 - also turns on the MPS fallback

# folders that never hold the weights the tests look for; skipping them keeps the search to a second
# (<root>/downloads holds a copy of each weight, hard-linked into the repo folders, but the tests need the copy inside
# the repo, because some loaders find their code relative to the weight's folder)
SKIP = {"venv-video", "venv-mediapipe", "venv-tts", "cache", "downloads", "node_modules", ".git", "__pycache__", "tmp"}

def find(root, pattern):
    hits = []
    for d, sub, files in os.walk(root):
        sub[:] = [s for s in sub if s not in SKIP]
        hits += [os.path.join(d, f) for f in fnmatch.filter(files, pattern)]
    hits.sort()
    if not hits:
        raise FileNotFoundError(f"{pattern} não encontrado em {root}")
    return hits[-1]

def t_torch(root):
    import torch
    dev = device()
    x = torch.randn(256, 256, device=dev) @ torch.randn(256, 256, device=dev)
    return f"torch {torch.__version__} em {describe(dev)} ({float(x.abs().mean()):.2f})"

def t_whisperx(root):
    import whisperx, faster_whisper  # noqa: F401 - models download on first real use
    return f"whisperx e faster-whisper {faster_whisper.__version__} importam"

def t_sam2(root):
    import numpy as np, torch
    from sam2.build_sam import build_sam2
    from sam2.sam2_image_predictor import SAM2ImagePredictor
    dev = device()
    ck = find(root, "sam2.1_hiera_base_plus.pt")
    pred = SAM2ImagePredictor(build_sam2("configs/sam2.1/sam2.1_hiera_b+.yaml", ck, device=dev))
    img = np.zeros((256, 256, 3), np.uint8); img[64:192, 64:192] = 255
    pred.set_image(img)
    m, s, _ = pred.predict(point_coords=np.array([[128, 128]]), point_labels=np.array([1]), multimask_output=False)
    from hydra.core.global_hydra import GlobalHydra
    GlobalHydra.instance().clear()          # Cutie also uses hydra; without this it refuses to start
    empty_cache(dev)
    return f"máscara {int(m[0].sum())} px, score {float(s[0]):.2f} em {dev}"

def t_cutie(root):
    import torch
    from cutie.inference.inference_core import InferenceCore
    model = load_cutie(find(root, "cutie-base-mega.pth"))         # get_default_model() only works on NVIDIA
    proc = InferenceCore(model, cfg=model.cfg)
    dev = next(model.parameters()).device
    img = torch.rand(3, 128, 128, device=dev); mask = torch.zeros(128, 128, device=dev); mask[32:96, 32:96] = 1
    with torch.inference_mode():
        proc.step(img, mask, objects=[1]); p = proc.step(img)
    return f"propagou máscara ({tuple(p.shape)}) em {dev}"

def t_depth(root):
    import numpy as np, torch
    sys.path.insert(0, os.path.dirname(os.path.dirname(find(root, "depth_anything_v2_vits.pth"))))
    from depth_anything_v2.dpt import DepthAnythingV2
    m = DepthAnythingV2(encoder="vits", features=64, out_channels=[48, 96, 192, 384])
    m.load_state_dict(torch.load(find(root, "depth_anything_v2_vits.pth"), map_location="cpu"))
    dev = device()
    m = m.to(dev).eval()
    d = m.infer_image(np.random.randint(0, 255, (240, 320, 3), np.uint8), 266)    # picks cuda/mps/cpu itself
    return f"mapa de profundidade {d.shape} em {dev}"

def t_ben2(root):
    import torch
    from PIL import Image
    from ben2 import BEN_Base
    dev = device()
    m = BEN_Base().to(dev).eval(); m.loadcheckpoints(find(root, "BEN2_Base.pth"))
    out = m.inference(Image.new("RGB", (256, 256), (120, 160, 200)))
    return f"recorte {out.size} {out.mode} em {dev}"

def t_opencv(root):
    import cv2
    assert hasattr(cv2, "FaceDetectorYN"), "build sem FaceDetectorYN (provavelmente o headless antigo)"
    return f"opencv {cv2.__version__}"

def t_yunet(root):
    import cv2, numpy as np
    det = cv2.FaceDetectorYN.create(find(root, "face_detection_yunet_*.onnx"), "", (320, 240), 0.75, 0.3, 50)
    _, faces = det.detect(np.zeros((240, 320, 3), np.uint8))
    return f"YuNet carregou ({0 if faces is None else len(faces)} rostos numa imagem preta)"

def t_mediapipe(root):
    import mediapipe as mp, numpy as np
    from mediapipe.tasks.python import vision, BaseOptions
    det = vision.FaceDetector.create_from_options(
        vision.FaceDetectorOptions(base_options=BaseOptions(model_asset_path=find(root, "blaze_face_short_range.tflite"))))
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.zeros((240, 320, 3), np.uint8)))
    return f"mediapipe {mp.__version__}, {len(r.detections)} rostos numa imagem preta"

def t_tts(root):
    import kokoro_onnx, soundfile  # noqa: F401
    from importlib.metadata import version
    from phonemizer.backend import EspeakBackend
    import espeakng_loader
    EspeakBackend.set_library(espeakng_loader.get_library_path())
    os.environ["ESPEAK_DATA_PATH"] = espeakng_loader.get_data_path()   # kokoro-onnx sets these two itself
    ph = EspeakBackend("pt-br").phonemize(["bom dia"])[0].strip()   # the step Kokoro needs before speaking
    return f"kokoro-onnx {version('kokoro-onnx')}, fonemas de 'bom dia': {ph}"

def t_threejs(root):
    import shutil, subprocess
    from pathlib import Path
    build = Path(root) / "motion/node_modules/three/build/three.module.js"
    if not build.exists():
        raise FileNotFoundError(f"{build} não encontrado")
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node não encontrado")
    # import the ES module in Node and build a tiny scene graph (no GPU needed for this check)
    body = ("const s = new T.Scene(); const m = new T.Mesh(new T.BoxGeometry(), new T.MeshStandardMaterial());"
            "s.add(m); m.rotation.y = 1; m.updateMatrixWorld(); console.log(T.REVISION + ' ' + s.children.length);")
    js = "import('" + build.as_uri() + "').then(T => { " + body + " })"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise RuntimeError(out.stderr.strip()[-300:])
    rev, n = out.stdout.split()
    return f"three.js r{rev} importou e montou uma cena com {n} objeto"

TESTS = ["torch", "whisperx", "sam2", "cutie", "depth", "ben2", "opencv", "yunet", "mediapipe", "threejs", "tts"]

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", required=True)
    p.add_argument("--only", default="", help="padrão: todos menos mediapipe e tts (cada um tem seu venv)")
    a = p.parse_args()
    root = os.path.abspath(a.root)
    if os.path.abspath(os.getcwd()) == root:
        sys.exit("rode fora da pasta raiz (a pasta sam2/ ali esconde o pacote instalado)")
    names = [n for n in a.only.split(",") if n] or [n for n in TESTS if n not in ("mediapipe", "tts")]
    failed = 0
    for n in names:
        t = time.time()
        try:
            msg = globals()[f"t_{n}"](root)
            print(f"OK      {n:9s} {msg}  [{time.time() - t:.1f}s]", flush=True)
        except Exception as e:                    # noqa: BLE001 - report and keep testing the rest
            failed += 1
            print(f"FALHOU  {n:9s} {type(e).__name__}: {e}", flush=True)
            traceback.print_exc(limit=2)
    sys.exit(1 if failed else 0)
