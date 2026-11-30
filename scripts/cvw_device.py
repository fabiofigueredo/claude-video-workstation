"""Escolhe onde os modelos de IA rodam e carrega os que precisam de cuidado fora de uma GPU NVIDIA.

Use nos scripts do projeto (com o Python do venv de vídeo), em vez de escrever "cuda" fixo:

    import sys; sys.path.insert(0, r"<pasta da skill>/scripts")
    from cvw_device import device, describe, load_cutie
    dev = device()            # "cuda" (NVIDIA), "mps" (Mac com chip Apple) ou "cpu"
    print(describe(dev))

Importar este módulo antes do torch já liga PYTORCH_ENABLE_MPS_FALLBACK=1: no Mac, uma operação que a GPU da
Apple ainda não tem roda na CPU em vez de parar o script com erro.
"""
import os

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")


def device(prefer=None):
    """cuda > mps > cpu. prefer (ou a variável CVW_DEVICE) força um deles."""
    import torch
    want = prefer or os.environ.get("CVW_DEVICE")
    if want:
        return want
    if torch.cuda.is_available():
        return "cuda"
    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        return "mps"
    return "cpu"


def describe(dev):
    import platform
    import torch
    if dev == "cuda":
        return torch.cuda.get_device_name(0)
    if dev == "mps":
        return f"GPU do chip Apple (MPS, {platform.machine()})"
    return "CPU"


def empty_cache(dev):
    """Libera a memória de vídeo entre planos (o equivalente de torch.cuda.empty_cache em cada aparelho)."""
    import torch
    if dev == "cuda":
        torch.cuda.empty_cache()
    elif dev == "mps":
        torch.mps.empty_cache()


def load_cutie(weights, dev=None):
    """Monta o Cutie no aparelho pedido.

    O get_default_model() do Cutie chama .cuda() e torch.load sem map_location, então quebra em qualquer máquina
    sem NVIDIA (Mac ou só CPU). Esta função faz o mesmo que ele, mas no aparelho certo.
    weights: caminho de cutie-base-mega.pth (normalmente <raiz>/Cutie/weights/cutie-base-mega.pth).
    """
    import torch
    import cutie
    from hydra import compose, initialize_config_dir
    from hydra.core.global_hydra import GlobalHydra
    from omegaconf import open_dict
    from cutie.model.cutie import CUTIE
    from cutie.inference.utils.args_utils import get_dataset_cfg

    dev = dev or device()
    GlobalHydra.instance().clear()                # SAM2 also uses hydra; a second initialize would fail
    # cutie can be a namespace package (no __init__.py, so __file__ is None); __path__ works either way
    with initialize_config_dir(version_base="1.3.2", config_dir=os.path.join(list(cutie.__path__)[0], "config"),
                               job_name="cvw"):
        cfg = compose(config_name="eval_config")
    with open_dict(cfg):
        cfg["weights"] = os.path.abspath(weights)
    get_dataset_cfg(cfg)
    model = CUTIE(cfg).to(dev).eval()
    model.load_weights(torch.load(cfg.weights, map_location=dev, weights_only=True))
    return model
