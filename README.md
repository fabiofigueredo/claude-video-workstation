# Claude Video Workstation

**A [Claude Code](https://claude.com/claude-code) skill that turns your computer into an AI-assisted video editing workstation — tailored to the video you are about to make.**

**Uma skill do [Claude Code](https://claude.com/claude-code) que transforma seu computador numa estação de edição de vídeo assistida por IA, sob medida para o vídeo que você vai fazer.**

[![Site](https://img.shields.io/badge/site-GitHub%20Pages-4DFFF3)](https://fabiofigueredo.github.io/claude-video-workstation/)
[![License: MIT](https://img.shields.io/badge/license-MIT-0E0D0C)](LICENSE)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-F2EDE6)
![EN / PT-BR](https://img.shields.io/badge/lang-EN%20%2F%20PT--BR-5d5750)

[![Demo: a 60 s commercial made with the skill, step by step / Demo: um comercial de 60 s feito com a skill, passo a passo](docs/assets/passo-a-passo.jpg)](https://fabiofigueredo.github.io/claude-video-workstation/#demo)

**Site, demo video and docs / Site, vídeo de exemplo e documentação:** https://fabiofigueredo.github.io/claude-video-workstation/

[English](#english) · [Português](#português)

> Community project. Not affiliated with or endorsed by Anthropic. "Claude" is a trademark of Anthropic.
> Projeto da comunidade, sem vínculo nem endosso da Anthropic. "Claude" é marca registrada da Anthropic.

---

## English

### What it is

Claude Video Workstation is a **skill**: a package of instructions and scripts that Claude Code loads when you ask for it. You ask in plain language ("I'm starting a new video project, set up my environment"), and Claude then:

- interviews you about the project;
- installs exactly the tools that video needs;
- explains each tool while it installs;
- tests everything;
- hands you an organized project folder with a usage guide.

After that, you edit by talking to Claude: "cut the long pauses", "make it vertical following the face", "add big animated captions", "blur the background of the wide shots".

### What it is for

- **Starting a new video project** of any kind: YouTube, Reels/TikTok/Shorts, corporate or ad, class or tutorial, event, interview, testimonial.
- **Setting up a new machine** for AI-assisted editing without hunting for tools, CUDA versions and model weights.
- **Adding capabilities later.** Run it again and it installs only what is missing, e.g. AI effects on a project that started with cuts only.
- **Adding 3D motion** to any video — openers, logo stings, product shots — without leaving the editing chat.
- **Learning the toolset.** Every component is introduced with what it does in *your* project and how to ask for it.

### How it works

1. **Workstation check.** Before any question, Claude looks for a workstation folder this skill created earlier (a registry in `~/.claude` plus a quick scan of each disk).
   - **First run:** you are told that one folder will be created on your machine (suggested on the data disk with most free space, e.g. `D:/ClaudeVideo`) to hold the AI tools, models, download caches and three.js. Then the base is installed: ffmpeg, git, Node, Python 3.12, the ffmpeg skill and HyperFrames.
   - **Next runs:** that folder is found and reused. Nothing already there is downloaded again.
2. **Project folder.** You give the project a name and a place; Claude creates `Brutos/` (raw), `Musica/`, `Graficos/`, `Referencias/`, `work/` and `Entregas/` (deliveries) and tells you where to drop your footage, music, brand assets and, if you have one, a reference video in the style you want.
3. **Project conversation.** Claude first reads what you dropped in (resolution, fps, duration, HDR, audio), so it does not ask what the files already answer. A reference video is analysed for cut rhythm and average shot length, with a 12-frame contact sheet for color, framing and text style; Claude tells you what it will take from it and you confirm. Then two short rounds of multiple-choice questions: video type, where it will be shown, graphics and motion, speech and image, music and style.
4. **Install plan and guided installation.** Your answers become a plan with only what the workstation still lacks, what each item is for in your project and the download size. After you approve, Claude explains each component before installing it. The installer:
   - picks the right PyTorch CUDA build for your GPU;
   - locks versions so later installs cannot silently swap CUDA for CPU;
   - fetches each repository at a fixed, tested commit and checks every model file against its SHA-256;
   - resumes interrupted downloads and is safe to re-run.
5. **Smoke test.** Every model runs a real inference on your GPU (or CPU). You see what works.
6. **Project files.** `CLAUDE.md`, the project brief and environment paths, so every future Claude session starts informed; and `COMO-USAR.md`, your guide with example requests rewritten for your video type and installed tools.

### What it is made of

| Component | What it does for your video | GPU | Approx. download |
|---|---|---|---|
| [ffmpeg](https://ffmpeg.org) + [ffmpeg skill](https://github.com/MastroMimmo/ffmpeg-skill) | Cuts, formats, color, HDR→SDR, straightening, audio mix, export. Always installed. | no | ~200 MB |
| [HyperFrames](https://github.com/heygen-com/hyperframes) (plugin) | Animated titles, name tags, captions, text cards rendered from HTML. | no | ~200 MB |
| [three.js](https://github.com/mrdoob/three.js) | **3D motion** inside HyperFrames: logos and text in relief, spinning products, particles, camera fly-throughs, rendered with a transparent background. | WebGL (any GPU) | ~5 MB |
| [PyTorch](https://pytorch.org) | Engine for the AI models; CUDA build chosen per GPU. | — | ~2.8 GB |
| [WhisperX](https://github.com/m-bain/whisperX) | Speech-to-text with word timestamps: captions, cutting pauses, finding the best lines. | optional | ~3.5 GB |
| [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | Fast face detection: framing checks and the seed for person cutouts. | no | <1 MB |
| [SAM 2.1](https://github.com/facebookresearch/sam2) | Cuts out a person or object from a click or a detected face. | recommended | ~320 MB |
| [Cutie](https://github.com/hkchengrex/Cutie) | Tracks that cutout through the whole shot, frame by frame, without flicker. | recommended | ~180 MB |
| [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) | Per-pixel depth: realistic background blur, darkening only the background. | recommended | ~100 MB |
| [BEN2](https://github.com/PramaLLC/BEN2) | High-precision background removal for photos and thumbnails. | recommended | ~1.1 GB |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Face landmarks: reframe 16:9 into 9:16 following whoever is speaking. | no | ~5 MB |
| [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (kokoro-onnx) | **Local voice-over** for HyperFrames' `tts`: narration when the footage has no speech, in Portuguese, English and more. | no | ~0.5 GB |

The combination YuNet → SAM 2.1 → Cutie → Depth Anything is what makes effects like *text passing behind the person* and *lens-like background blur* possible.

#### Repository layout

```
SKILL.md                     the playbook Claude follows (Portuguese)
scripts/workstation.py       finds, creates and registers the workstation folder (reused on later runs)
scripts/check_env.py         read-only diagnosis, incl. disk space vs. plan
scripts/new_project.py       creates the project folders; scans what the user dropped in; analyses reference videos
scripts/setup_ai_stack.py    installs the chosen AI components; re-runnable, --dry-run
scripts/smoke_test.py        real inference test of each component
references/necessidades.md   maps interview answers to components
references/componentes.md    plain-language guide to each component, with example requests
references/armadilhas.md     known errors and their fixes (Windows/CUDA/OpenCV/Hydra…)
assets/CLAUDE.projeto.md     template: project brief + environment for Claude
assets/COMO-USAR.md          template: usage guide for the user
assets/threejs-cena/         tested HyperFrames + three.js starter scene (importmap, addons,
                             seek-driven frames, transparent background) and copiar_three.py
docs/                        project site (GitHub Pages) with the demo video
```

### Requirements

- Claude Code (CLI, desktop app or IDE extension).
- Windows 10/11, Linux or macOS (Apple silicon for the AI components; Intel Macs get everything except the PyTorch-based models).
- Disk space depends on the plan: **under 2 GB** for cuts, text and 3D motion, **up to ~20 GB** with every AI component.
- An NVIDIA GPU with 4 GB+ is recommended for AI effects on video. Cuts, text, captions and vertical reframing work without one. Pascal cards (GTX 10xx) are supported via the CUDA 12.6 build. On a Mac with Apple silicon (M1 or newer) the models run on the chip's GPU through PyTorch's MPS backend (new; slower than a dedicated NVIDIA card).

### Installation

Clone the repository into your Claude Code skills folder:

```bash
# macOS / Linux
git clone https://github.com/fabiofigueredo/claude-video-workstation ~/.claude/skills/claude-video-workstation
```

```powershell
# Windows (PowerShell)
git clone https://github.com/fabiofigueredo/claude-video-workstation "$env:USERPROFILE\.claude\skills\claude-video-workstation"
```

Then open a **new** Claude Code session so the skill is loaded.

### Usage

Ask Claude in your own words, for example:

> I'm starting a new video project, set up my editing environment.

> Prepare this machine for editing Reels with animated captions.

> Run the Claude Video Workstation again and add the AI background blur.

Claude will ask its questions, show the plan and wait for your OK before installing anything. When it finishes, open a new session **inside the project folder** and start editing:

- "transcribe the raw footage and show me the best 30 seconds"
- "reframe to 9:16 following the face"
- "big animated captions, one highlighted word at a time"
- "blur the background of the wide shots"
- "make a 5-second opener with our logo in 3D metal, spinning as the camera pushes in"
- "export a Reels version under 90 seconds"

#### Using the scripts without Claude

They only need Python's standard library:

```bash
python scripts/workstation.py find
python scripts/workstation.py register --root D:/AI
python scripts/new_project.py create --dir "D:/Videos/My project"
python scripts/check_env.py --root D:/AI --need-gb 8
py -3.12 scripts/setup_ai_stack.py --root D:/AI --only whisperx,yunet,mediapipe --dry-run
py -3.12 scripts/setup_ai_stack.py --root D:/AI --only whisperx,yunet,mediapipe
D:/AI/venv-video/Scripts/python scripts/smoke_test.py --root D:/AI --only torch,whisperx,yunet
```

The components are `torch`, `whisperx`, `sam2`, `cutie`, `depth`, `ben2`, `opencv`, `yunet`, `mediapipe`, `threejs` (installed with npm) and `tts` (Kokoro voice-over). Base dependencies (`torch`, `opencv`) are added automatically when needed.

### Good to know

- **One workstation folder per machine.** Pick it without accents or spaces (e.g. `D:/ClaudeVideo`); some libraries fail silently on such paths. It is registered in `~/.claude/claude-video-workstation.json`, and every later project reuses it. Set `CVW_ROOT` to point the skill at another folder.
- **Separate Python environments:** `venv-video` (PyTorch stack), `venv-mediapipe`, because MediaPipe pins its own OpenCV, and `venv-tts` for Kokoro, which HyperFrames' `tts` finds through `HYPERFRAMES_PYTHON`.
- **Versions are recorded** in `<root>/stack.json` and locked in `<root>/pin.txt`.
- **Install time is mostly download** (the CUDA build of PyTorch alone is 2.9 GB). To keep it short, the installer:
  - uses [uv](https://github.com/astral-sh/uv) for parallel package downloads, falling back to pip;
  - downloads model weights in the background while packages install, over several connections per file ([aria2](https://aria2.github.io) if present);
  - builds SAM2 without fetching a second PyTorch;
  - skips PyTorch for light plans (vertical reframing);
  - prefetches the WhisperX speech model and alignment model for the project's language.
- **Reuse downloads:** packages are cached in `<root>/cache` and weights in `<root>/downloads`. Reinstalling, or copying both folders to a new machine's root, needs almost no internet.
- **Install only what you need now.** Anything left out can be added later with one command, in minutes.
- **Troubleshooting:** every error hit while building this skill, with its fix, is in [`references/armadilhas.md`](references/armadilhas.md).

### Origin

This skill was extracted from a real project: a multi-camera interview documentary edited end to end with Claude Code. That edit included:

- syncing six cameras;
- converting iPhone HDR;
- straightening tilted shots;
- animated cards and name tags;
- depth-based background blur;
- text behind people.

The toolset and every pitfall documented here came from that work.

### Credits and licenses

This repository contains only instructions and installer scripts, under the [MIT License](LICENSE). It downloads third-party software and model weights, each under its own license, so review them before commercial use: [SAM 2](https://github.com/facebookresearch/sam2/blob/main/LICENSE), [Cutie](https://github.com/hkchengrex/Cutie/blob/main/LICENSE), [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) (the *Small* model is Apache-2.0; larger ones are non-commercial), [BEN2](https://github.com/PramaLLC/BEN2), [WhisperX](https://github.com/m-bain/whisperX/blob/main/LICENSE), [MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/LICENSE), [OpenCV Zoo](https://github.com/opencv/opencv_zoo), [HyperFrames](https://github.com/heygen-com/hyperframes), [three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE) (MIT), [ffmpeg-skill](https://github.com/MastroMimmo/ffmpeg-skill), [FFmpeg](https://ffmpeg.org/legal.html).

---

## Português

### O que é

O Claude Video Workstation é uma **skill**: um pacote de instruções e scripts que o Claude Code carrega quando você pede. Você pede em linguagem natural ("vou começar um projeto de vídeo novo, prepara o ambiente"), e o Claude então:

- conversa com você sobre o projeto;
- instala exatamente as ferramentas de que aquele vídeo precisa;
- explica cada ferramenta enquanto instala;
- testa tudo;
- entrega uma pasta de projeto organizada, com um guia de uso.

Depois disso, você edita conversando com o Claude: "corta as pausas longas", "deixa vertical seguindo o rosto", "põe legendas animadas grandes", "desfoca o fundo dos planos abertos".

### Para que serve

- **Começar um projeto de vídeo novo** de qualquer tipo: YouTube, Reels/TikTok/Shorts, institucional ou publicidade, aula ou tutorial, evento, entrevista, depoimento.
- **Preparar uma máquina nova** para edição assistida, sem caçar ferramentas, versões de CUDA e pesos de modelos.
- **Adicionar recursos depois.** Rode de novo e ela instala só o que falta, por exemplo efeitos de IA num projeto que começou só com cortes.
- **Pôr motion 3D** em qualquer vídeo (aberturas, vinhetas de logo, produto em 3D) sem sair da conversa de edição.
- **Aprender o conjunto de ferramentas.** Cada componente é apresentado com o que faz no *seu* projeto e como pedir.

### Como funciona

1. **Checagem da estação.** Antes de qualquer pergunta, o Claude procura uma pasta de estação criada antes por esta skill (um registro em `~/.claude` e uma olhada rápida em cada disco).
   - **Primeira vez:** você fica sabendo que será criada uma pasta na sua máquina (sugerida no disco de dados com mais espaço, por exemplo `D:/ClaudeVideo`) para guardar as ferramentas de IA, os modelos, os caches de download e o three.js. Depois entra a base: ffmpeg, git, Node, Python 3.12, a skill ffmpeg e o HyperFrames.
   - **Próximas vezes:** essa pasta é encontrada e reaproveitada. Nada do que já está lá é baixado de novo.
2. **Pasta do projeto.** Você dá um nome e um lugar ao projeto; o Claude cria `Brutos/`, `Musica/`, `Graficos/`, `Referencias/`, `work/` e `Entregas/` e diz onde colocar os vídeos, as trilhas, os arquivos da marca e, se quiser, um vídeo de referência no estilo que você busca.
3. **Conversa sobre o projeto.** O Claude lê primeiro o que você colocou (resolução, fps, duração, HDR, áudio), para não perguntar o que os arquivos já respondem. O vídeo de referência é analisado (ritmo de cortes, duração média dos planos e uma folha com 12 quadros para cor, enquadramento e textos); o Claude diz o que vai aproveitar dele e você confirma. Depois vêm duas rodadas curtas de perguntas com opções: tipo de vídeo, onde vai passar, grafismo e motion, fala e imagem, trilha e estilo.
4. **Plano e instalação explicada.** As respostas viram um plano só com o que a estação ainda não tem, dizendo para que serve cada item no seu projeto e quanto ocupa. Com o seu ok, o Claude explica cada componente antes de instalar. O instalador:
   - escolhe o build do PyTorch certo para a sua GPU;
   - trava as versões, para que instalações futuras não troquem CUDA por CPU sem avisar;
   - baixa cada repositório num commit fixo e testado, e confere cada arquivo de modelo pelo SHA-256;
   - retoma downloads interrompidos e pode ser rodado de novo sem problema.
5. **Teste.** Cada modelo faz uma inferência real na GPU (ou CPU), e você vê o que funciona.
6. **Arquivos do projeto.** `CLAUDE.md`, com o briefing e os caminhos do ambiente, para toda sessão futura começar informada; e `COMO-USAR.md`, o seu guia, com pedidos de exemplo reescritos para o seu tipo de vídeo e as ferramentas instaladas.

### Do que é composta

| Componente | O que faz pelo seu vídeo | GPU | Download aprox. |
|---|---|---|---|
| [ffmpeg](https://ffmpeg.org) + [skill ffmpeg](https://github.com/MastroMimmo/ffmpeg-skill) | Cortes, formatos, cor, HDR→SDR, endireitar câmera, mixagem, exportação. Sempre instalado. | não | ~200 MB |
| [HyperFrames](https://github.com/heygen-com/hyperframes) (plugin) | Títulos, nomes, legendas e cartões animados feitos em HTML. | não | ~200 MB |
| [three.js](https://github.com/mrdoob/three.js) | **Motion 3D** dentro do HyperFrames: logo e texto em relevo, produto girando, partículas, câmera voando, com fundo transparente. | WebGL (qualquer GPU) | ~5 MB |
| [PyTorch](https://pytorch.org) | Motor dos modelos de IA; build CUDA escolhido pela GPU. | — | ~2,8 GB |
| [WhisperX](https://github.com/m-bain/whisperX) | Transcrição com tempo por palavra: legendas, cortar pausas, achar as melhores falas. | opcional | ~3,5 GB |
| [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | Detector de rostos rápido: confere enquadramento e dá o ponto de partida dos recortes. | não | <1 MB |
| [SAM 2.1](https://github.com/facebookresearch/sam2) | Recorta uma pessoa ou objeto a partir de um clique ou do rosto detectado. | recomendada | ~320 MB |
| [Cutie](https://github.com/hkchengrex/Cutie) | Segue o recorte pelo plano inteiro, quadro a quadro, sem tremer. | recomendada | ~180 MB |
| [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) | Profundidade por pixel: desfoque de fundo realista, escurecer só o fundo. | recomendada | ~100 MB |
| [BEN2](https://github.com/PramaLLC/BEN2) | Recorte de fundo de alta precisão em fotos e miniaturas. | recomendada | ~1,1 GB |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | Pontos do rosto: reenquadrar 16:9 em 9:16 seguindo quem fala. | não | ~5 MB |
| [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (kokoro-onnx) | **Locução local** para o `tts` do HyperFrames: narração quando o material não tem fala, em português, inglês e outros. | não | ~0,5 GB |

A combinação YuNet → SAM 2.1 → Cutie → Depth Anything é o que permite efeitos como *texto passando atrás da pessoa* e *desfoque de fundo de lente*.

#### Estrutura do repositório

```
SKILL.md                     o roteiro que o Claude segue
scripts/workstation.py       acha, cria e registra a pasta da estação (reaproveitada nas próximas vezes)
scripts/check_env.py         diagnóstico (só lê), incluindo espaço em disco x plano
scripts/new_project.py       cria as pastas do projeto; lê o que o usuário colocou; analisa vídeos de referência
scripts/setup_ai_stack.py    instala os componentes de IA escolhidos; pode rodar de novo, tem --dry-run
scripts/smoke_test.py        teste real de cada componente
references/necessidades.md   das respostas da conversa aos componentes
references/componentes.md    guia didático de cada componente, com pedidos de exemplo
references/armadilhas.md     erros conhecidos e correções (Windows/CUDA/OpenCV/Hydra…)
assets/CLAUDE.projeto.md     modelo: briefing + ambiente, para o Claude
assets/COMO-USAR.md          modelo: guia de uso, para o usuário
assets/threejs-cena/         cena inicial testada de HyperFrames + three.js (importmap, addons,
                             quadros guiados pelo tempo, fundo transparente) e copiar_three.py
docs/                        site do projeto (GitHub Pages) com o vídeo de exemplo
```

### Requisitos

- Claude Code (CLI, app desktop ou extensão de IDE).
- Windows 10/11, Linux ou macOS (chip Apple para os componentes de IA; Mac Intel tem tudo menos os modelos que usam PyTorch).
- O espaço depende do plano: **menos de 2 GB** para cortes, textos e motion 3D, **até ~20 GB** com todos os componentes de IA.
- GPU NVIDIA com 4 GB ou mais, recomendada para efeitos de IA em vídeo. Cortes, textos, legendas e reenquadramento vertical funcionam sem ela. Placas Pascal (GTX 10xx) são suportadas pelo build CUDA 12.6. Num Mac com chip Apple (M1 ou mais novo), os modelos rodam na GPU do chip pelo backend MPS do PyTorch (suporte novo; mais lento que uma NVIDIA dedicada).

### Instalação

Clone o repositório na pasta de skills do Claude Code:

```bash
# macOS / Linux
git clone https://github.com/fabiofigueredo/claude-video-workstation ~/.claude/skills/claude-video-workstation
```

```powershell
# Windows (PowerShell)
git clone https://github.com/fabiofigueredo/claude-video-workstation "$env:USERPROFILE\.claude\skills\claude-video-workstation"
```

Depois abra uma sessão **nova** do Claude Code, para a skill ser carregada.

### Como usar

Peça ao Claude com suas palavras, por exemplo:

> Vou começar um projeto de vídeo novo, prepara o ambiente de edição.

> Prepara esta máquina para editar Reels com legendas animadas.

> Roda o Claude Video Workstation de novo e acrescenta o desfoque de fundo com IA.

O Claude faz as perguntas, mostra o plano e espera o seu OK antes de instalar qualquer coisa. No fim, abra uma sessão nova **dentro da pasta do projeto** e comece a editar:

- "transcreve o bruto e me mostra os melhores 30 segundos"
- "reenquadra para 9:16 seguindo o rosto"
- "legendas animadas grandes, uma palavra destacada por vez"
- "desfoca o fundo dos planos abertos"
- "faz uma abertura de 5 s com o logo em 3D metálico girando e a câmera se aproximando"
- "exporta uma versão para Reels com menos de 90 segundos"

#### Usando os scripts sem o Claude

Eles só usam a biblioteca padrão do Python:

```bash
python scripts/workstation.py find
python scripts/workstation.py register --root D:/IA
python scripts/new_project.py create --dir "D:/Videos/Meu projeto"
python scripts/check_env.py --root D:/IA --need-gb 8
py -3.12 scripts/setup_ai_stack.py --root D:/IA --only whisperx,yunet,mediapipe --dry-run
py -3.12 scripts/setup_ai_stack.py --root D:/IA --only whisperx,yunet,mediapipe
D:/IA/venv-video/Scripts/python scripts/smoke_test.py --root D:/IA --only torch,whisperx,yunet
```

Os componentes são `torch`, `whisperx`, `sam2`, `cutie`, `depth`, `ben2`, `opencv`, `yunet`, `mediapipe`, `threejs` (instalado via npm) e `tts` (locução Kokoro). As bases (`torch`, `opencv`) entram automaticamente quando necessárias.

### Bom saber

- **Uma pasta de estação por máquina.** Escolha um caminho sem acentos nem espaços (ex.: `D:/ClaudeVideo`), porque algumas bibliotecas falham em silêncio nesses caminhos. Ela fica registrada em `~/.claude/claude-video-workstation.json` e todo projeto seguinte a reaproveita. Para apontar a skill para outra pasta, use a variável `CVW_ROOT`.
- **Ambientes Python separados:** `venv-video` (pilha PyTorch), `venv-mediapipe`, porque o MediaPipe fixa o próprio OpenCV, e `venv-tts` para o Kokoro, que o `tts` do HyperFrames acha pela variável `HYPERFRAMES_PYTHON`.
- **As versões ficam registradas** em `<raiz>/stack.json` e travadas em `<raiz>/pin.txt`.
- **O tempo de instalação é quase todo download** (só o PyTorch com CUDA tem 2,9 GB). Para encurtar, o instalador:
  - usa o [uv](https://github.com/astral-sh/uv), que baixa os pacotes em paralelo, com o pip de reserva;
  - baixa os pesos dos modelos em segundo plano enquanto os pacotes instalam, com várias conexões por arquivo ([aria2](https://aria2.github.io), se estiver instalado);
  - compila o SAM2 sem baixar um segundo PyTorch;
  - não instala o PyTorch nos planos leves (reenquadramento vertical);
  - já baixa o modelo de fala do WhisperX e o de alinhamento do idioma do projeto.
- **Reaproveite os downloads:** os pacotes ficam em `<raiz>/cache` e os pesos em `<raiz>/downloads`. Reinstalar, ou copiar as duas pastas para a raiz de outra máquina, quase não usa a internet.
- **Instale só o que vai usar agora.** O que ficou de fora entra depois com um comando, em poucos minutos.
- **Problemas:** todos os erros encontrados na construção desta skill, com a correção, estão em [`references/armadilhas.md`](references/armadilhas.md).

### Origem

Esta skill nasceu de um projeto real: um documentário de entrevistas com várias câmeras, editado do início ao fim com o Claude Code. A edição incluiu:

- sincronizar seis câmeras;
- converter o HDR do iPhone;
- endireitar planos tortos;
- cartões e nomes animados;
- desfoque de fundo por profundidade;
- texto atrás das pessoas.

As ferramentas e cada armadilha documentada aqui vieram desse trabalho.

### Créditos e licenças

Este repositório contém só instruções e scripts de instalação, sob a [Licença MIT](LICENSE). Ele baixa softwares e pesos de modelos de terceiros, cada um com a própria licença, então confira antes de uso comercial: [SAM 2](https://github.com/facebookresearch/sam2/blob/main/LICENSE), [Cutie](https://github.com/hkchengrex/Cutie/blob/main/LICENSE), [Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2) (o modelo *Small* é Apache-2.0; os maiores são não comerciais), [BEN2](https://github.com/PramaLLC/BEN2), [WhisperX](https://github.com/m-bain/whisperX/blob/main/LICENSE), [MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/LICENSE), [OpenCV Zoo](https://github.com/opencv/opencv_zoo), [HyperFrames](https://github.com/heygen-com/hyperframes), [three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE) (MIT), [ffmpeg-skill](https://github.com/MastroMimmo/ffmpeg-skill), [FFmpeg](https://ffmpeg.org/legal.html).
