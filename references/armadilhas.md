# Armadilhas conhecidas (e a correção de cada uma)

Todas aconteceram de verdade na montagem do ambiente de referência (Windows 11, Python 3.12, GTX 1050 Ti). Procure a mensagem de erro aqui antes de improvisar.

## Instalação

**O torch virou versão de CPU (`torch.cuda.is_available()` dá False depois de instalar outra coisa).**
Algum pacote pediu `torch` e o pip baixou o do PyPI, que é só CPU. Correção:

```bash
pip install --force-reinstall --no-deps torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu126
```

Prevenção: todo `pip install` (ou `uv pip install --python <venv>`) nesse venv usa `-c <raiz>/pin.txt`.

**A rede caiu no meio do download do torch (~2,5 GB).**
Use `--resume-retries 10` no pip (pip 25+). Em conexões muito ruins, baixe a roda com `curl -C -` (que retoma) e instale o arquivo `.whl` local com `--no-deps`.

**A instalação está lenta.**
Quase sempre é a internet: o torch CUDA sozinho tem 2,9 GB. O `setup_ai_stack.py` já faz o que dá para fazer:
- instala com o uv, que baixa vários pacotes em paralelo;
- baixa os pesos dos modelos junto com a instalação dos pacotes, com várias conexões por arquivo (aria2c, se estiver no PATH);
- compila o SAM2 com `--no-build-isolation`. Sem isso, o pip baixa um segundo torch só para compilar;
- só instala o torch se algum item escolhido precisar dele (YuNet, OpenCV e MediaPipe não precisam);
- guarda pacotes em `<raiz>/cache` e pesos em `<raiz>/downloads`. Reinstalar, criar outro ambiente ou montar outra máquina copiando essas duas pastas quase não usa a internet.

Mais que isso, só instalando menos: deixe os efeitos pesados para quando o projeto pedir.

**`uv` falhou num passo.**
O script repete o mesmo passo com o pip sozinho. Para usar só o pip, rode com `--installer pip`.

**Cutie: `netifaces` falha pedindo Microsoft Visual C++ 14.0.**
O `netifaces` só é usado no treino. Instale os outros requisitos e depois `pip install --no-deps -e Cutie`. O `setup_ai_stack.py` já faz isso.

**SAM2: erro compilando a extensão CUDA (`nvcc` ou `cl.exe` não encontrado).**
A extensão é opcional (só pós-processa máscaras). Instale com `SAM2_BUILD_CUDA=0` e `SAM2_BUILD_ALLOW_ERRORS=1`.

**BEN2: `ModuleNotFoundError: timm` (ou `cv2`, ou `wheel`).**
O BEN2 não declara todas as dependências. Instale `timm`, `huggingface_hub` e `einops` com o pin, e depois `pip install --no-deps -e BEN2`.

**`AttributeError: module 'cv2' has no attribute 'FaceDetectorYN'`, ou `imshow` não funciona.**
O `opencv-python-headless` (puxado por algum pacote) está sombreando o build completo. Desinstale o headless e reinstale `opencv-python==5.1.0.95 --force-reinstall --no-deps`.

**MediaPipe e opencv brigando.**
O MediaPipe fixa o próprio `opencv-contrib-python`. Por isso ele fica em `venv-mediapipe`, separado do venv com torch.

**`conteúdo diferente do esperado (sha256 …)`.**
O arquivo de pesos baixado não bate com o conferido pela skill: download corrompido, proxy que trocou o conteúdo ou o autor republicou o arquivo. O script já apagou a cópia ruim. Rode de novo; se repetir, baixe pelo navegador a partir do link da linha `$`, confira o SHA-256 (`certutil -hashfile <arquivo> SHA256` no Windows, `sha256sum` no Linux) e só então coloque em `<raiz>/downloads`.

**`The kokoro-onnx package is not installed` ao rodar `hyperframes tts`.**
O comando de locução do HyperFrames usa o Python que acha no PATH. Instale o componente `tts` (`setup_ai_stack.py --only tts`) e rode o comando com `HYPERFRAMES_PYTHON=<raiz>/venv-tts/Scripts/python.exe` (no macOS e no Linux, `bin/python`). Não instale o `kokoro-onnx` no `venv-video`: ele traz outro `onnxruntime` e outra `numpy`.

**A skill não achou a estação que já existe.**
O registro fica em `~/.claude/claude-video-workstation.json`. Se a pasta mudou de disco ou de nome, rode `python scripts/workstation.py register --root <novo caminho>`. A busca automática só olha o primeiro nível de cada disco (`D:/ClaudeVideo` sim, `D:/Ferramentas/ClaudeVideo` não); para outro lugar, registre ou defina a variável `CVW_ROOT`.

## Uso

**`ModuleNotFoundError: sam2.build_sam` ou config do SAM2 não encontrada ao rodar um script.**
O script foi executado de dentro da pasta raiz, e a pasta `sam2/` do repositório sombreia o pacote instalado. Rode os scripts de outra pasta.

**`ValueError: GlobalHydra is already initialized` ao carregar o Cutie depois do SAM2.**
Os dois usam Hydra. Entre um e outro, chame:

```python
from hydra.core.global_hydra import GlobalHydra
GlobalHydra.instance().clear()
```

**Cutie não acha os pesos.**
O `get_default_model()` procura `./weights`. Faça `os.chdir(<raiz>/Cutie)` antes de chamar e volte depois.

**`cv2.imwrite` retorna False e não grava nada (sem erro).**
O caminho tem acentos ou caracteres fora do ASCII (comum no Windows em português, como "Usuários" ou "Vídeos de ação"). Use:

```python
cv2.imencode(".jpg", img)[1].tofile(caminho)
```

O mesmo vale para `cv2.imread`: use `cv2.imdecode(np.fromfile(caminho, np.uint8), cv2.IMREAD_COLOR)`.

**Falta de memória na GPU (CUDA out of memory) numa placa de 4 GB.**
- Use o Cutie com `max_internal_size = 480`.
- Use o Depth Anything `vits` com entrada de 392 px.
- Chame `torch.cuda.empty_cache()` entre planos.
- Rode um lote de cada vez.

**YuNet não acha rosto no primeiro quadro.**
O plano pode começar num detalhe (mãos, objeto). Procure nos primeiros 30 quadros e no quadro do meio antes de desistir.

## ffmpeg

**`Unsupported input (Error number -129 occurred)` ou `Could not open encoder before EOF`, só em alguns clipes.**
Visto no ffmpeg 9 com ProRes 10 bits de banco de imagens. O arquivo não informa a curva de transferência de cor (`color_transfer=unknown` no `ffprobe`), e o ffmpeg 9 se recusa a converter. Comece o filtro com `setparams=color_trc=bt709,` (é o que um arquivo SDR sem essa informação quer dizer). Para tirar um quadro em PNG, passe ainda por `scale` e `format=yuv420p` antes de `-pix_fmt rgb24`. O `new_project.py` já faz isso sozinho na análise de referências; antes, um ProRes assim dava "0 cortes" sem erro e nenhuma folha de quadros. Não use esse `setparams` em material com curva informada, HDR principalmente.

**Imagem do iPhone lavada ou acinzentada.**
É HLG (HDR). Converta antes da correção de cor:

```
zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p
```

Isso exige um ffmpeg com `libzimg` (build "full").

**Câmera torta.**
1. Meça o ângulo numa linha que deveria ser horizontal (borda de mesa, prateleira).
2. Gire o quadro **inteiro da fonte** com `rotate=<rad>:ow=iw:oh=ih` antes de recortar.
3. Recorte só o zoom mínimo para esconder os cantos pretos.

Girar a fonte inteira, e não o recorte, aproveita a sobra de resolução do 4K.

## three.js (motion 3D)

**`Failed to resolve module specifier "three"` no render, ou quadro vazio.**
Um addon (`examples/jsm`) importa `three` pelo nome, e a página não tem importmap. Use o importmap de `assets/threejs-cena/index.html` (`"three"` e `"three/addons/"` apontando para `./lib/three/`) e rode `copiar_three.py` para trazer o addon.

**`three.module.min.js` não existe.**
A partir da r18x o build vem dividido em `three.module.js` + `three.core.js`, sem versão minificada. Copie os dois; o `copiar_three.py` já faz isso.

**Animação pula, repete ou sai diferente a cada render.**
A cena está usando `requestAnimationFrame`, `THREE.Clock`, `performance.now()` ou `Math.random()`. O HyperFrames renderiza quadros fora de ordem e em paralelo, então cada quadro tem que ser função só do tempo `t` do evento `hf-seek`. Para partículas, gere as posições uma vez com um gerador com semente (mulberry32) e calcule o estado em `t`.

**Quadros pretos ou transparentes demais.**
Crie o `WebGLRenderer` com `preserveDrawingBuffer: true` e `alpha: true`, e chame `renderer.render()` dentro do `renderAt(t)`. Se usar bloom, um único pixel NaN escurece o quadro inteiro: limite valores que podem dividir por zero.

## Mac com chip Apple (MPS)

Suporte novo. Os itens abaixo vêm do código e da documentação de cada projeto; serão confirmados (ou corrigidos) conforme a skill rodar em Macs de verdade.

**`NotImplementedError: The operator ... is not currently implemented for the MPS device`.**
Alguma operação ainda não existe na GPU da Apple. Com `PYTORCH_ENABLE_MPS_FALLBACK=1` ela roda na CPU e o resto segue na GPU. Importar `cvw_device` (pasta `scripts/` da skill) antes do torch já liga isso; num script solto, defina a variável antes de `import torch`.

**`TypeError: Cannot convert a MPS Tensor to float64 dtype`.**
A GPU da Apple não tem float64. Converta com `.float()` (ou `np.float32`) antes de mandar o tensor para `mps`.

**Cutie: `AssertionError: Torch not compiled with CUDA enabled`.**
O `get_default_model()` do Cutie chama `.cuda()`. Monte com `load_cutie()` do `cvw_device.py`, que faz o mesmo no aparelho certo (e também resolve máquinas só com CPU).

**`opencv-python` não instala no macOS antigo.**
A versão 5.1 só tem pacote pronto para macOS 15 ou mais novo. Num macOS anterior, rode o instalador com `--opencv` apontando para uma versão 4.x com pacote para o seu sistema (a 4.x também tem `FaceDetectorYN`).

**Mac com processador Intel.**
O PyTorch não publica mais versões para ele. O instalador para com uma mensagem; yunet, mediapipe e threejs funcionam normalmente.

**macOS: o ffmpeg do Homebrew não tem `zscale` (`ffmpeg_zscale` aparece com `--`).**
Visto no primeiro Mac de teste. O `brew install ffmpeg` comum passou a vir sem `libzimg`. Instale `brew install ffmpeg-full` e ponha a pasta dele na frente do PATH: `echo 'export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"' >> ~/.zshrc`, depois abra um terminal novo e rode o `check_env.py` de novo.

**A skill ffmpeg não aparece no Claude Code.**
Visto no primeiro Mac de teste. O repositório dela traz `ffmpeg.md` em vez de `SKILL.md`. Crie o link (`ln -s ffmpeg.md SKILL.md` na pasta da skill; no Windows, uma cópia) e acrescente `SKILL.md` ao `.git/info/exclude`, para o `git pull` continuar funcionando.

**HyperFrames: arquivos do Git LFS ficaram como "ponteiros".**
Visto no primeiro Mac de teste, sem o `git-lfs` instalado. Os arquivos afetados são exemplos e mídia de demonstração do plugin. Se algum render do HyperFrames reclamar de arquivo inválido, instale `brew install git-lfs`, rode `git lfs install` e reinstale o plugin.

**O WhisperX não usa a GPU do Mac.**
É esperado: o faster-whisper (CTranslate2) não tem backend Metal. A transcrição roda na CPU com `compute_type="int8"`, que nos chips Apple costuma ficar na ordem do tempo real do áudio.
