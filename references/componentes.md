# Guia dos componentes

Use este guia para apresentar cada componente ao usuário durante a instalação e para preencher o `COMO-USAR.md`. Cada seção traz:

- o que é;
- para que serve;
- exemplos de pedido ao Claude;
- o que precisa para rodar.

Adapte os exemplos ao tipo de vídeo do usuário em vez de repetir este texto.

---

## ffmpeg (programa + skill)

**O que é:** o "canivete suíço" de vídeo e áudio, usado por quase todo editor profissional por baixo dos panos. A skill ffmpeg ensina o Claude a usá-lo bem.

**Para que serve:**
- cortar e juntar;
- converter formatos e reduzir tamanho;
- recortar para 9:16 ou 1:1;
- corrigir cor e endireitar câmera torta;
- converter HDR de iPhone para SDR;
- trocar ou limpar áudio, mixar trilha com a fala e deixar o volume no padrão da plataforma;
- exportar a versão final.

**Exemplos de pedido:**
- "corta do 0:12 ao 1:40 e junta com o segundo arquivo"
- "deixa o volume no padrão do YouTube"
- "exporta uma versão leve para WhatsApp"

**Precisa:** nada além do programa. Roda em qualquer máquina.

---

## HyperFrames (plugin)

**O que é:** um sistema que cria gráficos animados com HTML e os transforma em vídeo, quadro a quadro. O Claude escreve a animação e o HyperFrames renderiza.

**Para que serve:**
- títulos e cartões de texto animados;
- nome e cargo de quem fala ("lower thirds");
- legendas estilizadas;
- vinhetas, chamadas e textos sobre o vídeo com transparência.

**Exemplos de pedido:**
- "cria um cartão com a frase X, com a palavra-chave em negrito"
- "põe o nome da pessoa no canto inferior esquerdo nos primeiros 5 segundos"
- "legendas grandes, palavra por palavra, estilo Reels"

**Precisa:** Node 18+. No primeiro render ele baixa sozinho um Chrome headless. Não depende de GPU.

---

## three.js (motion 3D)

**O que é:** a biblioteca de 3D mais usada da web. Dentro das animações do HyperFrames, ela desenha cenas 3D quadro a quadro, que viram vídeo com fundo transparente.

**Para que serve:**
- logo ou texto em relevo entrando, girando ou se montando;
- produto em 3D (a partir de um modelo `.glb`) com luz de estúdio;
- partículas, formas abstratas, fundos animados;
- câmera "voando" por uma cena, transições 3D;
- gráficos de dados em 3D.

**Exemplos de pedido:**
- "faz uma abertura de 5 s com o logo em 3D metálico girando e a câmera se aproximando"
- "um fundo de partículas azuis se movendo devagar, para pôr atrás do título"
- "mostra o produto (Graficos/produto.glb) girando sobre fundo transparente"

**Precisa:** Node e HyperFrames. Não precisa de CUDA: usa o WebGL da placa de vídeo pelo navegador do render. Funciona em GPU integrada, só que mais devagar. Cada animação leva a própria cópia do three.js em `lib/three/` (o script `copiar_three.py` faz isso), então o render não depende de internet.

---

## PyTorch (torch)

**O que é:** a base que faz os modelos de IA rodarem, de preferência na placa de vídeo (GPU NVIDIA) ou, no Mac, na GPU do chip Apple.

**Para que serve:** o usuário não usa diretamente. É o "motor" do WhisperX, SAM2, Cutie, Depth Anything e BEN2.

**Precisa:** GPU NVIDIA para velocidade máxima (build CUDA). Num Mac com chip Apple (M1 ou mais novo), roda na GPU do chip pelo MPS, mais devagar que uma NVIDIA dedicada. Sem nenhuma das duas, roda em CPU, bem mais devagar. Mac com processador Intel não tem mais PyTorch.

---

## WhisperX

**O que é:** transcrição automática de fala com o momento exato de cada palavra.

**Para que serve:**
- gerar legendas;
- achar e cortar pausas, gaguejos e repetições;
- localizar falas ("onde ela fala de família?") e montar o vídeo a partir do texto;
- sincronizar câmeras pelo que foi dito.

**Exemplos de pedido:**
- "transcreve todos os brutos"
- "tira as pausas acima de 0,7 s"
- "me mostra os 3 melhores trechos de até 20 s sobre o tema X"
- "gera legendas em português"

**Precisa:** funciona em CPU (mais lento) e em GPU. O modelo de fala (`medium`, ~1,5 GB) e o de alinhamento do idioma do projeto (~1,2 GB em português) são baixados na instalação, para a primeira transcrição já começar rápida.

---

## YuNet

**O que é:** um detector de rostos pequeno e rápido.

**Para que serve:**
- saber onde está cada pessoa no quadro;
- enquadrar automaticamente;
- dar o ponto de partida para recortar a pessoa (SAM2).

**Exemplos de pedido:**
- "confere se algum plano cortou a cabeça de alguém"
- "centraliza o rosto no recorte vertical"

**Precisa:** só o opencv. Roda bem em CPU.

---

## SAM 2.1

**O que é:** um modelo da Meta que recorta qualquer objeto ou pessoa a partir de um clique ou de uma caixa.

**Para que serve:** criar a máscara da pessoa num quadro do vídeo. Essa máscara é a base de desfocar o fundo, trocar o fundo ou pôr texto atrás da pessoa.

**Exemplos de pedido:**
- "recorta a pessoa deste plano"
- "isola o produto em cima da mesa"

**Precisa:** GPU recomendada (~1,5 GB de memória de vídeo).

---

## Cutie

**O que é:** um modelo que "segue" uma máscara pelo vídeo inteiro.

**Para que serve:** pega o recorte que o SAM2 fez num quadro e o propaga para todos os outros, com bordas estáveis que não tremem. Sem ele, o recorte só existiria numa imagem parada.

**Exemplos de pedido:** o usuário não chama o Cutie pelo nome. Ele entra sozinho quando o pedido é "desfoca o fundo deste plano" ou "texto passando atrás da pessoa".

**Precisa:** GPU recomendada.

---

## Depth Anything V2

**O que é:** um modelo que estima a distância de cada ponto da imagem até a câmera.

**Para que serve:** desfocar o fundo de forma realista (mais longe, mais desfocado, como uma lente cara). Também serve para efeitos de profundidade e para escurecer só o fundo.

**Exemplos de pedido:**
- "desfoca o fundo dos planos abertos"
- "escurece só o fundo deste plano, que ficou estourado"

**Precisa:** GPU recomendada. O modelo pequeno (~100 MB) usa pouca memória.

---

## BEN2

**O que é:** um modelo de recorte de fundo de alta precisão, bom em cabelo e bordas finas.

**Para que serve:** recortar pessoas em fotos, capas, miniaturas e quadros parados.

**Exemplos de pedido:**
- "tira o fundo desta foto"
- "faz uma miniatura com a pessoa recortada sobre fundo azul"

**Precisa:** GPU recomendada. O download é de ~1,1 GB.

---

## MediaPipe

**O que é:** um conjunto de modelos leves do Google para rosto e corpo (pontos dos olhos, boca, pose).

**Para que serve:**
- reenquadrar para vertical seguindo o rosto, com movimento suave;
- saber para onde a pessoa olha;
- detectar quem está falando quando há duas pessoas no quadro.

**Exemplos de pedido:**
- "transforma este vídeo 16:9 em 9:16 seguindo o rosto"
- "nos planos com duas pessoas, enquadra quem está falando"

**Precisa:** roda bem em CPU. Fica num ambiente Python separado.

---

## Kokoro (locução local)

**O que é:** um modelo pequeno de voz sintética (82 milhões de parâmetros) que roda no próprio computador, sem conta e sem internet depois do primeiro uso. O HyperFrames o usa no comando `tts`; a skill instala o `kokoro-onnx` num ambiente separado.

**Para que serve:**
- narração quando o material não tem fala (banco de imagens, produto, lugares);
- um rascunho de locução para aprovar o roteiro antes de gravar a voz de verdade;
- com o WhisperX, legendas com o tempo exato de cada palavra: alinhe o **texto do roteiro** ao áudio gerado (`whisperx.align` com o texto conhecido) em vez de transcrever, e as legendas saem com a grafia certa.

**Exemplos de pedido:**
- "gera a locução do roteiro com voz feminina em português, um pouco mais calma"
- "regrava só a frase 3 com outra palavra"

**Vozes em português:** `pf_dora` (feminina), `pm_alex` e `pm_santa` (masculinas), com `--lang pt-br`. Use `-s 0.9` a `0.95` para um ritmo mais calmo. Confira cada frase transcrevendo com o WhisperX: palavras curtas no fim da frase ("sol") às vezes saem alongadas; reescrever a frase resolve.

**Precisa:** roda em CPU, uma frase leva poucos segundos. O ambiente tem ~150 MB; o modelo (~330 MB) é baixado pelo HyperFrames na primeira locução. Rode o `tts` com `HYPERFRAMES_PYTHON=<raiz>/venv-tts/...python`.

---

## Desempenho de referência

Medido numa GTX 1050 Ti de 4 GB:

- **Recorte de pessoa com desfoque por profundidade** (YuNet → SAM2 → Cutie → Depth): ~0,8 s por quadro em Full HD. Um plano de 4 s leva ~1,5 min.
- **Memória de vídeo:** os quatro modelos juntos usam ~2,5 GB. Numa placa de 4 GB, processe um lote de cada vez.
- **HyperFrames:** ~0,1 s por quadro de animação 2D. Cenas 3D simples com three.js ficam numa faixa parecida; luz complexa e muitos objetos ficam mais lentas.
- **WhisperX:** em GPU, transcreve bem mais rápido que o tempo real. Em CPU, leva perto do tempo real.
