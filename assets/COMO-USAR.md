# Como editar {{NOME_DO_PROJETO}} com o Claude

Abra o Claude Code **dentro desta pasta**. Ele lê o `CLAUDE.md` e já sabe do que se trata o projeto e onde estão as ferramentas. Depois é só pedir em português, como pediria a um editor.

## Como trabalhar
- **Um pedido por vez, com o resultado que você quer ver.** Por exemplo, "corta as pausas e me mostra a versão de 60 s". Funciona melhor do que descrever o processo.
- **Peça prévia antes do render final.** Por exemplo, "me mostra 3 quadros desse plano", "gera uma versão em baixa resolução" ou "quanto tempo vai levar?".
- **Dê retorno concreto.** Por exemplo, "o texto está pequeno para o celular", "a câmera está torta, usa a prateleira como referência" ou "corta 2 s antes".
- **Os brutos nunca são alterados.** Tudo é gerado em `work/` e `Entregas/`, então dá para voltar atrás.
- **Use referências.** Coloque em `Referencias/` um vídeo no estilo que você quer e peça, por exemplo, "segue o ritmo de cortes da referência" ou "usa legendas no estilo da referência". Pode trocar ou acrescentar referências a qualquer momento.

## O que você tem instalado e como pedir
<!-- Quem gera este arquivo deve manter só as seções dos componentes instalados e adaptar os exemplos ao tipo de vídeo. -->

### Cortes, formatos, cor e áudio (ffmpeg)
- "junta os brutos na ordem do nome do arquivo e corta o início até eu entrar em cena"
- "exporta em 9:16 para Reels e em 16:9 para YouTube"
- "a cor da câmera 2 está mais quente que a da câmera 1, iguala"
- "deixa a fala clara e a música baixinha por baixo"

### Textos e animações (HyperFrames)
- "cria um título de abertura com o nome do projeto"
- "põe o nome e o cargo de cada pessoa na primeira vez que ela aparece"
- "legendas animadas grandes, uma palavra destacada por vez"

### Motion 3D (three.js no HyperFrames)
- "faz uma abertura com o logo em 3D girando e a câmera se aproximando"
- "partículas em movimento como fundo do título"
- "mostra o produto em 3D girando, com fundo transparente"

### Fala e legendas (WhisperX)
- "transcreve tudo e me mostra o texto com os tempos"
- "tira as pausas longas e os 'é...' e 'né'"
- "monta uma versão de 2 min com as melhores falas sobre X"

### Efeitos com IA (SAM2, Cutie, Depth Anything, YuNet)
- "desfoca o fundo dos planos abertos"
- "coloca a frase X passando atrás da pessoa"
- "escurece só o fundo deste plano"

### Vertical seguindo o rosto (MediaPipe, YuNet)
- "transforma o vídeo em 9:16 seguindo o rosto de quem fala"

### Locução gerada (Kokoro)
- "gera a locução do roteiro com voz feminina, um pouco mais calma"
- "troca a frase 2 por 'Desde o primeiro gole' e regrava só ela"

### Fotos e miniaturas (BEN2)
- "faz uma capa com a pessoa recortada sobre a cor da marca"

## Quanto tempo as coisas levam
Cortes, cor e áudio levam de segundos a poucos minutos. Animações de texto e cenas 3D levam alguns minutos. Os efeitos de IA em vídeo são os mais lentos: cerca de 1–2 min por plano de 4 s numa GPU NVIDIA de entrada, e mais num Mac. Para muitos planos, o Claude roda em segundo plano e avisa quando terminar.

## Precisa de mais alguma ferramenta?
Peça: "roda a skill claude-video-workstation de novo e instala também X". Ela instala só o que falta.
