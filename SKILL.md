---
name: claude-video-workstation
description: Monta no computador do usuário um ambiente para edição de vídeo assistida pelo Claude, sob medida para o projeto que ele vai fazer. Primeiro acha ou cria a pasta da estação de vídeo (reaproveitada nas próximas execuções, sem baixar tudo de novo), depois cria a pasta do projeto para o usuário colocar os arquivos e só então conversa sobre o vídeo (tipo, formato de entrega, material bruto, o que precisa: textos animados, legendas, motion 3D, cortes pela fala, efeitos de IA), e instala só o que falta entre ffmpeg, HyperFrames, three.js (motion 3D), WhisperX, SAM 2.1, Cutie, Depth Anything V2, BEN2, YuNet, MediaPipe e PyTorch CUDA, explicando cada componente enquanto instala, testa tudo e entrega a pasta do projeto com um guia de uso. Use sempre que o usuário quiser preparar, configurar, montar ou reinstalar um ambiente ou projeto de edição de vídeo com o Claude, "instalar as skills de vídeo", começar um projeto de vídeo novo, ou preparar outra máquina para editar vídeo, de qualquer tipo (YouTube, Reels/TikTok, institucional, aula, evento, entrevista, publicidade), mesmo que não cite as ferramentas pelo nome.
---

# Claude Video Workstation

O objetivo desta skill é deixar o usuário pronto para editar **o vídeo dele** com o Claude: com as ferramentas certas instaladas e uma pasta de projeto organizada. Ele também precisa sair sabendo o que cada ferramenta faz e como pedir cada coisa.

O usuário provavelmente não conhece os componentes. Por isso a skill conversa antes de instalar e explica durante a instalação. Ninguém deve sair daqui com 15 GB de modelos que não sabe usar, nem sem a ferramenta de que o projeto dele precisa.

## Visão geral

1. **Estação de trabalho:** achar ou criar a pasta das ferramentas e instalar a base. Vem sempre antes de tudo.
2. **Pasta do projeto:** criar as pastas e dizer ao usuário onde colocar os arquivos.
3. **Conversa sobre o projeto:** entender o vídeo e montar o plano do que falta instalar.
4. **Instalação explicada:** instalar só o que o plano pede e a estação ainda não tem, explicando cada componente antes.
5. **Teste:** cada componente roda de verdade.
6. **Arquivos do projeto:** briefing para o Claude e guia de uso para o usuário.
7. **Fechamento:** resumo e primeiros passos.

Os scripts ficam em `scripts/`, ao lado deste arquivo, e rodam com o caminho completo. O texto para explicar cada componente está em `references/componentes.md`. Leia esse arquivo antes da etapa 4.

Se houver uma ferramenta de perguntas com opções (como `AskUserQuestion`), use-a, porque é mais fácil para quem não é técnico. Senão, pergunte em texto.

## 1. Estação de trabalho

Antes de qualquer pergunta sobre o vídeo, descubra se esta máquina já tem uma estação montada por esta skill:

```bash
python scripts/workstation.py find
python scripts/check_env.py
```

O `workstation.py find` procura a estação no registro `~/.claude/claude-video-workstation.json` (gravado na primeira instalação) e, se não houver registro, no primeiro nível de cada disco. Só lê, não muda nada. O `check_env.py` mostra o que o sistema tem: ffmpeg, git, Node, Python 3.12, GPU, skill ffmpeg e plugin HyperFrames. Sem `--root`, ele usa a estação registrada.

**Se encontrou uma estação:** diga ao usuário, em uma ou duas frases, onde ela está e o que já tem, por exemplo "Achei sua estação em `D:/ClaudeVideo`, com WhisperX e motion 3D. Vou usar essa pasta, sem baixar de novo o que já está lá." Use essa raiz em todas as etapas seguintes. Se houver mais de uma, pergunte qual usar. Se a base do sistema ou do Claude Code tiver algo faltando, instale só isso (passos abaixo) e siga para a etapa 2.

**Se é a primeira vez:** antes de criar ou instalar qualquer coisa, explique ao usuário:

- que será criada **uma pasta na máquina dele** para a estação de vídeo. Ela guarda as ferramentas de IA, os modelos, os caches de download e o three.js. Nos próximos projetos a skill acha essa pasta e reaproveita tudo, sem baixar de novo;
- que as skills e plugins do Claude Code (skill ffmpeg e HyperFrames) ficam em `~/.claude`, porque é de lá que o Claude Code os carrega. O registro da estação também fica lá;
- o tamanho: a base tem cerca de 0,5 GB; as ferramentas de IA, que vêm depois e só se o vídeo precisar, podem chegar a 10–15 GB.

Proponha o caminho que o `find` sugere (`sugestao_nova`: o disco de dados com mais espaço, pasta `ClaudeVideo`). O caminho deve ficar sem acentos e sem espaços, porque vários modelos quebram assim (`references/armadilhas.md`). Com o ok do usuário, crie e registre:

```bash
python scripts/workstation.py register --root <raiz>
```

**Base do sistema.** Instale só o que o `check_env.py` marcou como faltando, e peça confirmação antes, porque instala programas na máquina.

| Ferramenta | Windows (winget) | Linux (apt) | macOS (brew) | Para quê |
|---|---|---|---|---|
| ffmpeg completo | `winget install Gyan.FFmpeg` | `sudo apt install ffmpeg` | `brew install ffmpeg-full` (veja abaixo) | todo corte, cor, áudio e exportação |
| git | `winget install Git.Git` | `sudo apt install git` | `brew install git` | skills e repositórios |
| Node 18+ | `winget install OpenJS.NodeJS.LTS` | NodeSource ou `nvm` | `brew install node` | HyperFrames e three.js |
| Python 3.12 | `winget install Python.Python.3.12` | `sudo apt install python3.12 python3.12-venv` | `brew install python@3.12` | ferramentas de IA |

- O ffmpeg precisa de `libx264`. Para material HDR precisa também de `zscale`. O build "full" do gyan.dev tem os dois, e o `check_env.py` confere.
- No macOS, o `ffmpeg` comum do Homebrew vem sem `zscale`. Use o `ffmpeg-full`, que tem os dois. Ele não entra no PATH sozinho: acrescente `export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"` ao `~/.zshrc` e abra um terminal novo. Se o `ffmpeg` comum já estiver instalado, pode ficar; o `ffmpeg-full` passa na frente.
- O driver NVIDIA quem instala é o usuário, pelo site da NVIDIA.
- Depois de instalar, abra um terminal novo (o PATH só atualiza assim) e rode o `check_env.py` de novo.

**Base do Claude Code.**

```bash
git clone --depth 1 https://github.com/MastroMimmo/ffmpeg-skill.git ~/.claude/skills/ffmpeg
claude plugin marketplace add heygen-com/hyperframes
claude plugin install hyperframes@hyperframes
```

- O repositório da skill ffmpeg traz `ffmpeg.md`, e o Claude Code só carrega uma skill que tenha `SKILL.md`. Depois do clone, crie o `SKILL.md` e esconda-o do git:
  - macOS/Linux: `cd ~/.claude/skills/ffmpeg && ln -s ffmpeg.md SKILL.md && echo SKILL.md >> .git/info/exclude`
  - Windows: `copy ffmpeg.md SKILL.md` na pasta da skill, mais a mesma linha no `.git\info\exclude`. Por ser uma cópia, repita o `copy` depois de cada atualização.
- Se a skill ffmpeg já existir, use `git -C ~/.claude/skills/ffmpeg pull`.
- Plugins e skills novos só carregam numa sessão nova do Claude Code. Lembre o usuário disso no fim.

## 2. Pasta do projeto

Pergunte só o nome do projeto e onde criá-lo, numa mensagem curta em texto livre. Sugira `<disco de dados>/Videos/<nome do projeto>`. Se o usuário já tem os brutos numa pasta, a pasta do projeto pode ser essa. Então crie a estrutura:

```bash
python scripts/new_project.py create --dir "<pasta do projeto>"
```

O script cria `Brutos/`, `Musica/`, `Graficos/`, `Referencias/`, `work/` e `Entregas/`, e não apaga nem sobrescreve nada que já exista. Mostre ao usuário o caminho completo e o que vai em cada pasta:

- `Brutos/`: os vídeos originais da câmera, com subpastas por câmera ou por dia se houver várias;
- `Musica/`: trilhas e efeitos sonoros;
- `Graficos/`: logo, fontes, imagens da marca, modelos 3D (`.glb`);
- `Referencias/` (opcional): um ou mais vídeos no estilo em que ele quer se basear (ritmo de cortes, cor, textos, enquadramento). Se a referência estiver só na internet, ele pode colar os links num arquivo `links.txt` nessa pasta;
- `work/` e `Entregas/`: ficam para o Claude e para as versões finais; o usuário não precisa mexer nelas.

Peça que ele copie os arquivos agora (ou quando tiver) e avise. Se ele ainda não gravou, siga mesmo assim.

## 3. Conversa sobre o projeto

Primeiro, veja o que o usuário colocou na pasta:

```bash
python scripts/new_project.py scan --dir "<pasta do projeto>"
```

O `scan` lê resolução, fps, duração, áudio e HDR (HLG ou PQ, típico de iPhone) de cada vídeo. Use isso para não perguntar o que os arquivos já respondem: quantas câmeras, se há gravação de tela, se há trilha em `Musica/`.

**Referência.** Se houver algo em `Referencias/`, analise antes das perguntas:

```bash
python scripts/new_project.py reference --dir "<pasta do projeto>"
```

Para cada vídeo, o script mede os cortes (detecção de cena), a duração média dos planos e grava em `work/referencias/` uma folha com 12 quadros espalhados pelo vídeo. Abra essa imagem e descreva ao usuário, em três ou quatro frases, o que vai aproveitar da referência: ritmo (por exemplo "um corte a cada 2 s"), formato, paleta e contraste, estilo e posição dos textos, enquadramento. Peça que ele confirme ou corrija, porque nem tudo numa referência é o que a pessoa quer copiar. Links em `links.txt` não são baixados: peça que ele descreva o que gosta neles ou que baixe o vídeo para a pasta. Para recriar a estrutura de uma referência plano a plano, o HyperFrames tem a skill `/reverse-any-video`.

Se a pasta estiver vazia, pergunte na rodada 2 se ele tem uma referência (opcional) e lembre que pode colocá-la em `Referencias/` a qualquer momento.

Depois entenda o que o usuário vai produzir. As respostas definem o que falta instalar e o briefing. Faça no máximo duas rodadas curtas e aceite "não sei ainda", recomendando um padrão.

**Rodada 1:** sempre, com estas quatro perguntas. Ferramentas de opções costumam aceitar até 4 opções por pergunta, mais uma resposta livre ("Outro"), e as listas abaixo já cabem nisso.

- **Tipo de vídeo:** entrevista/depoimento, conteúdo para redes, institucional/publicidade, aula/tutorial. Evento, aftermovie e outros entram pela resposta livre.
- **Onde vai passar:** YouTube/tela 16:9, Reels/TikTok/Shorts 9:16, telão ou apresentação, vários formatos.
- **Grafismo e motion** (múltipla escolha):
  - textos e títulos animados (cartões, nomes, chamadas);
  - legendas automáticas;
  - motion 3D (logo ou texto em relevo, produto girando, partículas, câmera voando);
  - nenhum desses.
- **Fala e imagem** (múltipla escolha):
  - cortes pela fala;
  - efeitos com IA (desfoque de fundo, recorte de pessoas, texto atrás da pessoa);
  - vertical seguindo o rosto;
  - nenhum desses.


**Rodada 2:** só o que ficou em aberto.

- **Material bruto:** só se a pasta `Brutos/` estiver vazia ou não responder. Opções: uma câmera, várias câmeras (talvez com áudio separado), gravação de tela, ainda não gravado.
- **Quais efeitos com IA:** só se marcou "efeitos com IA". Pergunte quais de fato (múltipla escolha): recorte da pessoa e texto atrás dela; desfoque de fundo realista; recorte em fotos e miniaturas. Cada um puxa componentes diferentes, e o que ficar de fora pode ser instalado depois em poucos minutos.
- **Idioma da fala:** só se o plano tiver WhisperX. O modelo de alinhamento do idioma é baixado na instalação (padrão: português).
- **Locução gerada:** só se os brutos não têm fala (o `scan` mostra vídeos sem áudio ou de banco de imagens) e o vídeo pede narração. Ofereça a voz local (componente `tts`) ou que o usuário grave a voz e a coloque em `Musica/`. Sem fala nenhuma, o WhisperX não tem o que transcrever.
- **Trilha musical:** sim, não ou ainda não sei. Se for sim, peça os arquivos em `Musica/` e registre no briefing.
- **Estilo ou referência:** só se `Referencias/` estiver vazia. Cores, fonte, um vídeo de exemplo (que pode ir para `Referencias/`). É opcional e vai para o briefing.

**Montar o plano.** Traduza as respostas em componentes com `references/necessidades.md`. Mostre o plano ao usuário numa tabela curta, com componente, para que serve no projeto dele e tamanho aproximado do download. Marque o que a estação já tem (lista `componentes` do `find`): isso não é baixado de novo. Peça confirmação antes de seguir. Ele pode tirar ou pôr itens.

Se o plano tiver IA, confira o espaço antes de instalar:

```bash
python scripts/check_env.py --root <raiz> --need-gb <GB do que falta>
```

Se o disco da raiz não tiver espaço (linha `disk_enough` marcada com `--`), pare e combine com o usuário. Um download que acaba o disco no meio deixa o ambiente pela metade.

Onde os modelos vão rodar (linha `gpu` do `check_env.py`):

- **GPU NVIDIA:** caminho mais rápido, com o build CUDA do PyTorch.
- **Mac com chip Apple (M1 ou mais novo):** os modelos rodam na GPU do chip pelo MPS, o backend Metal do PyTorch. Os efeitos de IA funcionam, mais devagar que numa NVIDIA dedicada. O WhisperX transcreve na CPU, que nesses chips é rápida o bastante. Mac com processador Intel não tem mais PyTorch: só os itens sem torch (yunet, mediapipe, threejs) funcionam.
- **Nenhuma das duas:** os efeitos de IA em vídeo rodam em CPU e ficam muito lentos (horas por minuto de vídeo). Diga isso claramente e deixe o usuário decidir se mantém esses itens.

## 4. Instalação explicada

Antes de instalar cada componente, apresente-o em duas ou três frases, a partir de `references/componentes.md`:

- o que é;
- o que vai fazer neste projeto, ligado às respostas da conversa;
- um exemplo de como pedir ao Claude depois.

É aqui que o usuário aprende a usar a ferramenta, então ligue sempre ao projeto dele. Por exemplo, "o WhisperX vai transcrever suas entrevistas com o tempo de cada palavra, para você poder pedir 'corta as pausas longas'". Evite o texto genérico. Os passos longos rodam em segundo plano; enquanto isso, explique o próximo componente em vez de ficar em silêncio. Se a estação já tem tudo o que o plano pede, diga isso e pule para a etapa 5.

**Ferramentas de IA e motion 3D.** Só o que o plano pede e a estação não tem, sempre na raiz da etapa 1. Use o Python 3.12 (`py -3.12` no Windows):

```bash
py -3.12 scripts/setup_ai_stack.py --root <raiz> --only <lista do plano> --lang <idioma> --dry-run   # mostre o plano
py -3.12 scripts/setup_ai_stack.py --root <raiz> --only <lista do plano> --lang <idioma>             # em segundo plano
```

No macOS e no Linux, troque `py -3.12` por `python3.12`.

- **Componentes:** `torch`, `whisperx`, `sam2`, `cutie`, `depth`, `ben2`, `opencv`, `yunet`, `mediapipe`, `threejs`, `tts`. O `torch` entra quando houver `whisperx`, `sam2`, `cutie`, `depth` ou `ben2`; o `opencv` entra quando houver `yunet`, `sam2`, `cutie`, `depth` ou `ben2`. O script inclui essas bases sozinho e avisa. O plano leve (vertical seguindo o rosto: `yunet`, `mediapipe`) não baixa o torch.
- **Velocidade:** o tempo é quase todo download (o torch CUDA tem 2,9 GB). Diga ao usuário uma estimativa a partir do total do plano e da internet dele (a 5 MB/s, 1 GB leva ~3,5 min). O script:
  - instala com o uv (vários pacotes em paralelo), refazendo com o pip qualquer passo em que o uv falhe;
  - baixa os pesos dos modelos desde o início, em paralelo com os pacotes;
  - compila o SAM2 sem baixar um segundo torch;
  - baixa já o modelo de fala do WhisperX (`--whisper-model`, padrão `medium`) e o de alinhamento do idioma (`--lang`), para a primeira transcrição não esperar.
- **Reaproveitar downloads:** pacotes ficam em `<raiz>/cache` e pesos em `<raiz>/downloads`. Para outra máquina, copie essas duas pastas para a nova raiz antes de rodar o script; quase nada vem da internet.
- **three.js:** vai para `<raiz>/motion/node_modules/three` via npm e não usa Python nem CUDA. Ele roda no WebGL do navegador que o HyperFrames usa para renderizar.
- **Mensagens do script:** antes de cada passo, o script imprime uma linha dizendo para que o componente serve. Use-a como deixa para a explicação.
- **Build do PyTorch:** o script escolhe pela GPU. Compute capability < 7.0 (GTX 10xx) usa `cu126`, porque o `cu128` não a suporta mais. GPUs mais novas usam `cu128`. No Mac com chip Apple usa `mps` (o pacote normal do PyPI, que já traz o backend Metal). Sem GPU, `cpu`. Para forçar, use `--cuda`.
- **Trava de versões:** depois, todo `pip install` no venv de vídeo deve usar `-c <raiz>/pin.txt`. Sem isso, o pip troca o torch CUDA por um de CPU sem avisar.
- **Rodar de novo:** pode. O script pula o que já está pronto e retoma downloads interrompidos.
- **Segurança:** os repositórios vêm num commit fixo, já testado, e cada arquivo de pesos é conferido pelo SHA-256 antes de ser usado. Se um download chegar diferente do esperado, o script apaga o arquivo e para com uma mensagem.
- **Ambientes:** `venv-video` (tudo com torch), `venv-mediapipe` (o MediaPipe fixa o próprio opencv) e, com `tts`, `venv-tts` (Kokoro). O comando `hyperframes tts` acha esse Python pela variável `HYPERFRAMES_PYTHON`, que os comandos do projeto definem na hora; o modelo (~330 MB) vem na primeira locução.
- **Resultado:** as versões ficam registradas em `<raiz>/stack.json`, e a raiz fica registrada para as próximas execuções da skill.

## 5. Teste

Rode **fora** da pasta raiz, porque a pasta `sam2/` de lá esconde o pacote instalado:

```bash
<raiz>/venv-video/Scripts/python scripts/smoke_test.py --root <raiz> --only <itens do plano, sem mediapipe>
<raiz>/venv-mediapipe/Scripts/python scripts/smoke_test.py --root <raiz> --only mediapipe
python scripts/smoke_test.py --root <raiz> --only threejs        # usa o Node; qualquer Python serve
<raiz>/venv-tts/Scripts/python scripts/smoke_test.py --root <raiz> --only tts
```

- No Linux e no macOS o caminho é `bin/python`.
- Teste também o ffmpeg com `ffmpeg -version`.
- Se o plano tiver textos animados, peça um render rápido de teste ao HyperFrames na sessão nova.
- Se o plano tiver motion 3D, faça um render de teste:
  1. Copie `assets/threejs-cena/` para `<projeto>/work/teste-3d/`.
  2. Rode lá `python copiar_three.py --root <raiz>`.
  3. Renderize com o CLI do HyperFrames (`render --format mov`).

  Devem aparecer 4 s de um objeto metálico entrando e girando sobre uma placa, com a câmera se aproximando e fundo transparente. Isso prova que a GPU, o WebGL, o importmap e os addons funcionam no render.
- Se algo falhar, procure a mensagem em `references/armadilhas.md` antes de tentar outra coisa.
- Conte o resultado ao usuário em linguagem simples, dizendo o que funcionou e o que não funcionou.

## 6. Arquivos do projeto

As pastas já existem desde a etapa 2. Agora acrescente os dois arquivos de texto (e subpastas em `Brutos/`, se houver várias câmeras ou dias e os arquivos estiverem soltos):

```
<projeto>/
  Brutos/       originais, nunca editar aqui (subpastas por câmera ou dia se houver várias)
  Musica/       trilhas
  Graficos/     logos, fontes, imagens da marca
  Referencias/  vídeos de referência (opcional); a análise fica em work/referencias/
  work/         scripts, segmentos, renders intermediários
  Entregas/     versões finais
  CLAUDE.md     de assets/CLAUDE.projeto.md
  COMO-USAR.md  de assets/COMO-USAR.md
```

- **`CLAUDE.md`:** é para o Claude. Contém o briefing (respostas da conversa), os caminhos do ambiente (tirados do `stack.json`) e os cuidados técnicos. Com ele, as próximas sessões começam já sabendo o que é o projeto e qual Python usar.
- **`COMO-USAR.md`:** é para o usuário. Traz um guia curto com pedidos de exemplo, só dos componentes instalados. Os exemplos do modelo são só ponto de partida.
  - Apague as seções dos componentes que não foram instalados.
  - Reescreva cada exemplo para o tipo de vídeo, o destino e o material do usuário, e tire os que não se aplicam. Por exemplo: "nome e cargo de cada pessoa" não serve num Reels de uma pessoa só; "versão de 2 min" não serve para conteúdo de 30–90 s; "música" só entra se houver trilha.
  - Antes de entregar, releia o guia como se fosse o usuário. Todo exemplo deve ser algo que ele pediria neste projeto.
- **Motion 3D (só se estiver no plano):** cada animação 3D é um projeto do HyperFrames dentro de `work/` (por exemplo `work/abertura-3d/`), começando de uma cópia de `assets/threejs-cena/`. O modelo já traz:
  - um importmap que resolve `three` e `three/addons/` para `./lib/three/`, porque os addons importam `three` pelo nome e sem o importmap a cena quebra;
  - o protocolo de quadro do HyperFrames: tudo é desenhado a partir do tempo `t` no evento `hf-seek`, sem `requestAnimationFrame` nem `Math.random` sem semente;
  - fundo transparente, para sobrepor ao vídeo.

  Depois de escrever a cena, rode `python copiar_three.py --root <raiz>` na pasta dela. O script copia o three.js e os addons que a cena importa (`GLTFLoader`, `TextGeometry`, `FontLoader`, `RoundedBoxGeometry`…), e com isso o render não depende de internet e a versão não muda no meio do projeto. Ele precisa ser rodado de novo quando a cena passar a importar outro addon.
- **Onde os modelos rodam:** os scripts do projeto não escrevem `"cuda"` fixo. Eles usam `scripts/cvw_device.py` desta skill (`device()` devolve `cuda`, `mps` ou `cpu`), e o `CLAUDE.md` do projeto registra isso. Assim o mesmo pedido funciona numa NVIDIA, num Mac com chip Apple ou só na CPU.
- **Preenchimento:** troque todos os marcadores `{{...}}` dos dois modelos. `{{SKILL_DIR}}` é a pasta desta skill (normalmente `~/.claude/skills/claude-video-workstation`), com o caminho completo.

## 7. Fechamento

Resuma para o usuário, em linguagem simples:

- o que foi instalado, para que serve no projeto dele e onde ficou;
- o resultado dos testes;
- o que ficou de fora e por quê;
- os três primeiros pedidos que ele pode fazer, adaptados ao projeto. Exemplo para um Reels: "transcreve o bruto e me mostra os melhores 30 segundos", "reenquadra para 9:16 seguindo o rosto", "coloca legendas animadas grandes". Exemplo para um institucional com motion 3D: "faz uma abertura com o logo em 3D girando e a câmera se aproximando";
- abrir uma sessão nova do Claude Code **dentro da pasta do projeto**, para carregar o plugin, a skill e o `CLAUDE.md`.

Se o usuário quiser instalar mais coisas depois, por exemplo efeitos de IA num projeto que começou só com cortes, esta mesma skill resolve. Ela acha a mesma estação e instala com `--only` só o que falta. O comando também fica no `CLAUDE.md` do projeto, para o Claude instalar sozinho quando um pedido precisar de um componente que não está lá.
