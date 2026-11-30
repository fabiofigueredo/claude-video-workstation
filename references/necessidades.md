# Das respostas da conversa ao plano de instalação

Monte o plano somando as linhas que se aplicam às respostas. Os itens repetidos entram uma vez só.

**Instale só o que o projeto vai usar agora.** Cada componente de IA custa minutos de download. Se um efeito é só uma possibilidade ("talvez um desfoque"), deixe de fora e registre no `CLAUDE.md` do projeto como instalar depois. É um comando só e leva poucos minutos, porque o torch já estará lá. Na dúvida, pergunte qual dos efeitos com IA o usuário quer de fato.

## Base: entra sempre

| Componente | Por quê |
|---|---|
| ffmpeg (programa) + skill ffmpeg | Todo corte, conversão, cor, áudio e exportação passa por ele. |
| git | Instalar a skill e os repositórios. |

## Pelo que o vídeo precisa

| Necessidade | Componentes | Observação |
|---|---|---|
| Textos e títulos animados (cartões, nomes, chamadas) | HyperFrames + Node | Vale também para vinhetas e textos sobre o vídeo com transparência. |
| Legendas automáticas | torch, whisperx (+ HyperFrames para animar) | O WhisperX gera o texto e os tempos. Sem HyperFrames, as legendas saem como `.srt` gravado no vídeo pelo ffmpeg. |
| Motion 3D (logo ou texto em relevo, produto girando, partículas, câmera voando, fundos 3D) | HyperFrames + Node, threejs | Roda no WebGL do navegador do HyperFrames. Não precisa de CUDA, mas uma GPU dedicada acelera muito o render. Para modelos 3D prontos, peça arquivos `.glb`/`.gltf` para `Graficos/`. |
| Cortes guiados pela fala (tirar pausas e erros, achar os melhores trechos) | torch, whisperx | Precisa de áudio com fala. |
| Recorte de pessoas no vídeo, texto atrás da pessoa | torch, opencv, yunet, sam2, cutie | Pesado. GPU NVIDIA recomendada. |
| Desfoque de fundo realista (por profundidade), escurecer só o fundo | torch, opencv, depth | Junte com sam2 + cutie se o desfoque tiver de respeitar o contorno da pessoa. |
| Recorte de pessoa em fotos, miniaturas, capas | torch, opencv, ben2 | Imagem parada; o BEN2 tem bordas melhores que o SAM2. |
| Reenquadrar 16:9 para 9:16 seguindo o rosto | opencv, yunet, mediapipe | Leve, roda bem em CPU. |
| Locução gerada (o material não tem fala, ou rascunho de narração) | tts (+ torch, whisperx para as legendas) | Leve, roda em CPU. Português, inglês, espanhol, francês, italiano e outros. Para legendas, alinhe o texto do roteiro ao áudio com o WhisperX. |
| Trilha e mixagem (ducking, volume padrão de plataforma) | — | Só ffmpeg. Sugira a pasta `Musica/`. |

## Pelo tipo de vídeo e pelo material: o que sugerir se o usuário não marcou

| Situação | Sugestão |
|---|---|
| Entrevista, depoimento, aula, podcast | whisperx (cortar pela fala é o maior ganho de tempo). |
| Várias câmeras com áudio separado | whisperx: a transcrição ajuda a sincronizar e a escolher a câmera. |
| Redes sociais (9:16) | HyperFrames (legendas grandes animadas) e reenquadrar vertical. Registre no briefing: entrega em 1080×1920; textos dentro da área segura (fora dos 15% de baixo e da lateral direita, onde ficam os botões do app); vídeos de 15–90 s; gancho nos 3 primeiros segundos. |
| Telão ou projeção | HyperFrames, com textos grandes. Registre no briefing: tamanho mínimo de 60 px para nomes e 70 px para frases em 1080p. |
| Institucional, publicidade | HyperFrames. Pergunte por logo, fonte e cores da marca para a pasta `Graficos/`. Sugira motion 3D se houver produto ou logo de destaque. |
| Abertura, vinheta, evento | Sugira motion 3D (logo em relevo, partículas) além dos textos animados. |
| Gravação de tela | whisperx para cortar pausas. HyperFrames para zoom e destaques. |
| Material HDR (iPhone em HLG ou PQ) | Confirme que o ffmpeg tem `zscale`. Registre no briefing que é preciso converter para SDR. |
| Mac com chip Apple (M1 ou mais novo) | Tudo funciona: os modelos rodam na GPU do chip (MPS). Os efeitos de IA em vídeo ficam mais lentos que numa NVIDIA; para muitos planos, combine trechos curtos ou deixe rodando em segundo plano. |
| Mac com processador Intel | Sem PyTorch: só yunet, mediapipe, threejs e o que é ffmpeg/HyperFrames. |
| Sem GPU NVIDIA nem chip Apple | Evite os efeitos de IA em vídeo. whisperx e yunet/mediapipe ainda funcionam em CPU. |

## Tamanhos aproximados (para mostrar no plano)

| Item | Download | Em disco |
|---|---|---|
| ffmpeg, git, Node | ~200 MB | ~600 MB |
| HyperFrames (plugin + Chrome headless no primeiro render) | ~200 MB | ~500 MB |
| torch CUDA (no Mac, ~0,1 GB: o build MPS é bem menor) | ~2,8 GB | ~6 GB |
| whisperx (+ modelo de fala medium e alinhamento do idioma, baixados na instalação) | ~0,5 GB + ~2,7 GB | ~4 GB |
| sam2 + cutie | ~0,5 GB | ~0,7 GB |
| depth | ~0,1 GB | ~0,1 GB |
| ben2 | ~1,1 GB | ~1,2 GB |
| yunet + mediapipe (sem torch) | ~0,1 GB + ~0,3 GB de pacotes | ~0,6 GB |
| threejs | ~5 MB (npm) | ~21 MB |
| tts (Kokoro) | ~0,1 GB de pacotes + ~0,33 GB de modelo no primeiro uso | ~0,5 GB |
