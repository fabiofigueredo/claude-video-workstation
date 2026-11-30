# Projeto de vídeo: {{NOME_DO_PROJETO}}

## Briefing (da conversa de setup)
- **Tipo de vídeo:** {{TIPO}}
- **Onde vai passar / formato:** {{DESTINO}}. Resolução e proporção de entrega: {{FORMATO_ENTREGA}}.
- **Material bruto:** {{MATERIAL}} ({{DETALHES_TECNICOS_DOS_BRUTOS}})
- **O vídeo precisa de:** {{NECESSIDADES}}
- **Estilo / referências:** {{ESTILO}}
- **O que aproveitar da referência:** {{REFERENCIA}} (vídeos em `Referencias/`, análise e folha de quadros em `work/referencias/`; escreva "nenhuma" se não houver)
- **Observações:** {{OBSERVACOES}}

Antes de decisões de corte, ritmo ou texto, releia o briefing. Se algo mudar no projeto, atualize esta seção.

## Pastas
- `Brutos/`: originais. Nunca sobrescrever.
- `Musica/`: trilhas.
- `Graficos/`: logo, fontes e imagens da marca.
- `Referencias/`: vídeos de referência de estilo. Servem de guia de ritmo, cor e texto; nunca entram no vídeo final.
- `work/`: scripts, segmentos e renders intermediários.
- `Entregas/`: versões finais, nomeadas como `{{NOME_DO_PROJETO}} - vN (descrição).mp4`.

## Ambiente (instalado pela skill claude-video-workstation)
- **Componentes instalados:** {{COMPONENTES}}
- **ffmpeg:** {{FFMPEG}}
- **Python com torch/GPU:** `{{PYTHON_VIDEO}}`
- **Python com MediaPipe:** `{{PYTHON_MEDIAPIPE}}`
- **Locução (Kokoro, se instalada):** rode `hyperframes tts` com `HYPERFRAMES_PYTHON={{RAIZ}}/venv-tts/Scripts/python.exe` (no macOS e no Linux, `bin/python`). Vozes em português: `pf_dora`, `pm_alex`, `pm_santa`, com `--lang pt-br`. Para as legendas, alinhe o texto do roteiro ao áudio com o WhisperX (`whisperx.align`), em vez de transcrever.
- **three.js (motion 3D):** `{{RAIZ}}/motion/node_modules/three`. Cada cena 3D é um projeto do HyperFrames em `work/`, criado a partir de `assets/threejs-cena/` da skill, com `copiar_three.py --root {{RAIZ}}` para levar a biblioteca e os addons para `lib/three/`.
- **Estação de vídeo (raiz das ferramentas):** `{{RAIZ}}`, registrada em `~/.claude/claude-video-workstation.json` e compartilhada por todos os projetos desta máquina. Os repositórios, os pesos e os caches ficam aqui; `stack.json` tem as versões. Nunca instale uma segunda cópia em outra pasta.
- **GPU:** {{GPU}}

## Cuidados técnicos
- Em qualquer `pip install` no venv de vídeo, use `-c {{RAIZ}}/pin.txt`. Sem isso, o pip troca o torch instalado por outro sem avisar.
- **Onde os modelos rodam:** nunca escreva `"cuda"` fixo. Comece os scripts de IA com `sys.path.insert(0, r"{{SKILL_DIR}}/scripts")` e `from cvw_device import device, empty_cache, load_cutie`, e use `dev = device()` (`cuda` numa NVIDIA, `mps` num Mac com chip Apple, senão `cpu`). Importar o `cvw_device` antes do torch já liga `PYTORCH_ENABLE_MPS_FALLBACK=1` no Mac.
- **Cutie:** monte com `load_cutie(<caminho de cutie-base-mega.pth>)`, não com `get_default_model()`: este chama `.cuda()` e só funciona em NVIDIA.
- Entre planos, libere a memória de vídeo com `empty_cache(dev)`.
- **Componente que falta:** se um pedido precisar de algo fora da lista instalada (por exemplo `depth` para desfoque de fundo), avise o usuário, diga o tamanho do download e, com o ok dele, rode `py -3.12 {{SKILL_DIR}}/scripts/setup_ai_stack.py --root {{RAIZ}} --only <componente>`. Depois teste com `smoke_test.py --only <componente>` e atualize a lista acima.
- Não rode scripts de dentro de `{{RAIZ}}`, porque a pasta `sam2/` esconde o pacote.
- Entre o SAM2 e o Cutie no mesmo processo, use `GlobalHydra.instance().clear()`.
- Grave imagens com `cv2.imencode(...)[1].tofile(caminho)`, porque caminhos com acento fazem o `cv2.imwrite` falhar em silêncio.
- Nas cenas 3D, use sempre o importmap do modelo (`three` → `./lib/three/three.module.js`) e desenhe a partir do tempo `t` do evento `hf-seek`, nunca com `requestAnimationFrame`.
- Erros conhecidos e correções: `references/armadilhas.md` da skill claude-video-workstation.
