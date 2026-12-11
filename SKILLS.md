# SKILLS.md — Manual de produção · Pokémon Tibia Style

Procedimentos reproduzíveis para criar, animar, revisar e exportar criaturas. As regras
obrigatórias estão em [`CLAUDE.md`](CLAUDE.md); as medições do padrão em
[`references/style/README.md`](references/style/README.md).

Fontes destiladas (consulte o original quando precisar de detalhe):

| Fonte | Conteúdo útil |
|---|---|
| `SKILL.md` + `core/pixel.js` (Codixel, este repo) | método referência → pixels, rig de ossos, bend de espinha, hue ramps, band/dither, selout, rim light, efeitos, checagens numéricas |
| `../pxl/SKILL.md`, `../pxl/reference.md` | DSL de sprites em texto, `shades()`, `selout`, `lint`, `trace`, `ascii`, spritesheet + JSON |
| `../aseprite-ai-artist/rules/*.md` | 62 regras de ofício com números e templates em grade; citadas abaixo como `rules/NN` |
| `../aseprite-ai-artist/docs/TOOLS.md`, `skills/*` | ferramentas MCP do Aseprite e fluxos (quando o Aseprite estiver conectado) |

Convenções: `P` = `require("<repo codixel>/core/pixel.js")`; `PXL` = `node <repo pxl>/bin/pxl.js`;
`QA` = `python3 tools/qa_sheet.py`; `OPS` = `python3 tools/sheet_ops.py`.

---

## 1. Pixel art profissional

**Princípios**
- Toda cor, todo pixel tem um motivo que dá para nomear (estrutura, luz, material). Pixel sem
  motivo é ruído.
- Trabalhe sempre em 1×; amplie só para olhar (vizinho mais próximo, fator inteiro).
- Ordem de correção (`rules/92`): escala → paleta → silhueta e luz → clusters e bandas →
  bordas → detalhes. Corrigir borda antes da paleta é retrabalho.

**Limiares objetivos de aprovação** (calibrados nas referências e em `rules/92`):

| Medida | Limite |
|---|---|
| Alpha parcial | 0 pixels |
| Pixels órfãos | 0 (no máximo um brilho de olho justificado por objeto) |
| Cores quase duplicadas | 0 pares |
| Cores por folha | 32 px ≤ 24 · 64 px ≤ 40 · 96 px ≤ 48 (+12 com treinador) |
| Contorno externo escuro | ≥ 60 % da borda |
| Base entre frames/direções | variação ≤ 1 px |
| Massa entre frames | ≤ 8 % (idle ≤ 2–4 %) |

**Marcas de arte gerada/reduzida (recusar)**: "mixels" (pixels de tamanhos diferentes),
centenas de cores, bordas com halo, anti-aliasing contra o fundo, gradiente liso, ruído
sal-e-pimenta. Teste de corrida (`rules/92` regra 3): leia uma linha e liste os comprimentos de
corrida da mesma cor; se forem múltiplos de um k > 1 é um arquivo ampliado limpo (reduza por k
com vizinho mais próximo); se forem irregulares, não tem conserto automático: redesenhe.

**Linhas e clusters**: linhas de 1 px pixel-perfect (degrau canto a canto, sem pixel extra
formando "L"; `P.pixelPerfect(mask, w, h)`); curvas com degraus que crescem/diminuem
monotonicamente (1-1-2-3, nunca 2-1-2); clusters com pelo menos 2–3 px, sem "bananas" de 1 px
no meio de áreas (`rules/10`, `rules/11`).

---

## 2. Criação de criaturas

### 2.1 Pedir referência (sempre para criatura complexa)
> "Para ficar no padrão, preciso de uma referência da criatura: um sprite (de preferência já em
> top-down), a arte oficial ou um concept. Você tem uma imagem? Se não tiver, posso tentar do
> zero, mas o resultado tende a ficar bem pior."

Se a referência parecer arte de terceiros e o jogo for publicado/comercial, avise uma vez sobre
direitos e siga a decisão do usuário.

### 2.2 Ficha de design (`creatures/<dex>_<nome>/notes.md`)
Escreva antes de desenhar (`rules/54`):
1. **Forma dominante**: círculo (amigável), quadrado (forte/estável), triângulo/espinho
   (agressivo), orgânico irregular. Ela vai na silhueta inteira e ecoa em olhos e membros.
2. **Elemento identificador** (o "charm point" que sobrevive ao teste de silhueta): a folha-asa
   do Tropius, a galhada do Xerneas, a mandíbula do Steelix.
3. **Cor assinatura** + 3–4 famílias de matiz (normalmente as da arte oficial) + 1 acento
   complementar (olhos, gema, chifre).
4. **Classe de tamanho → célula** (§3).
5. **Plano de direções e espelhamento** (§4.4).
6. **Partes móveis** (asas, cauda, galhada, treinador) e como se movem em cada animação.

### 2.3 Pipeline referência → sprite-base (Codixel)
Use quando a referência já está na perspectiva correta (ex.: sprite top-down existente, render
3/4 de cima). Faça um passo, mostre, peça aprovação.

```js
const P = require("/home/user/codixel/core/pixel.js");
let ref = P.load("creatures/0357_tropius/ref/ref.png");          // PNG simples
ref = P.trim(P.removeBg(ref, { tol: 48, erode: 1 }), 0);       // 1. fundo fora
// 2. pixels: quantizar em tamanho cheio para não virar mancha nos olhos, depois reduzir por moda
const q = P.quantize(ref, 40, { dither: true });
let px = P.resize(q.buf, 60, { mode: true });                   // largura-alvo da criatura
px = P.smoothEdge(P.cleanup(px, { tol: 20 }));                  // 3. órfãos e silhueta
P.save(P.sheet([{ buf: ref, label: "ref" }, { buf: px, label: "1x", scale: 1 },
                { buf: px, label: "6x", scale: 6 }]), "creatures/0357_tropius/preview/base.png");
```
Depois: **redesenho manual na grade** (é aqui que a qualidade nasce): converta para texto com
`PXL trace preview.png --w 60 --colors 32` (gera `.px.js` com paleta + grade), edite as linhas,
`PXL build` / `PXL ascii` / `PXL lint`. Contorno (`P.selout`) só no fim, nos frames finais.

### 2.4 Quando a referência está em outra perspectiva (arte oficial lateral/frontal)
Não há conversão automática de perspectiva. Procedimento:
1. Extraia da referência apenas **paleta** (`P.quantize(ref, 12).palette` → `P.hueRampFrom`),
   **proporções** e **traços** (olhos, padrões, elemento identificador).
2. Monte a vista S como **volumes simples iluminados de cima-esquerda** em tamanho 3× a 4×:
   `P.solid(buf, [P.ell(...), P.cap(...)], ramp, { light })` para corpo, cabeça e membros, com o
   topo da cabeça e do dorso visíveis (§4.1).
3. Reduza para 1× com `P.resize(..., { mode: true })` e quantize com a paleta fixa.
4. Redesenhe na grade (pxl ou Aseprite `draw grid`), comparando lado a lado com
   `references/style/ref_tropius_96.png`/`ref_xerneas_64.png` na mesma escala.
5. Mostre ao usuário a vista S **antes** de qualquer outra coisa.

Alternativa quando o usuário autorizar: gerar um concept top-down com IA a partir da referência
e usá-lo como referência intermediária (CLAUDE.md §7), nunca como asset.

### 2.5 Treinador montado (padrão Steelix)
Treinador chibi ~20 px de altura, sentado no ponto mais alto da cabeça/dorso da montaria, em
camada própria acima da montaria; mesma luz e contorno; acompanha o bob da montaria com 1 frame de
atraso; nas vistas N/E/W segue a regra de faces (§4.1). Exporte com e sem treinador (`_rider`).

---

## 3. Anatomia e proporções

**Classe de tamanho → célula** (proposta; confirmar com o usuário):

| Classe | Exemplo | Célula | Altura útil da criatura |
|---|---|---|---|
| Pequeno (≈ ≤ 0,7 m) | Pidgey, Pikachu | 32 | 18–30 px |
| Médio (≈ 0,8–1,9 m) | Noivern? Xerneas na ref. | 64 | 36–62 px |
| Grande / montaria (≈ ≥ 2 m) | Tropius, Steelix, Milotic | 96 | 55–95 px |
| Lendário/chefe | só com aprovação | 128 | — |

Regras:
- **A escala relativa é coerente dentro do jogo**, não realista: um Steelix (9 m) não pode ser 9×
  um humano; ele preenche a célula 96.
- Cabeça: em criaturas fofas 40–60 % da altura; ameaçadoras, cabeça menor e massa no tronco
  (`rules/30` regra 7, `rules/54` regra 6).
- Olho legível: ≥ 2×2 px em 32 px; brilho = 1 px claro.
- Membros: mínimo 2 px de cor dentro do contorno a partir de 24 px de altura (`rules/30` regra 11).
- Partes que se repetem (patas, folhas da asa) com área visível igual ±15 % (`P.partAreas`).
- Paridade: largura ímpar = coluna central única (rosto simétrico na vista S); escolha antes.
- Quadrúpede/ave/serpente: estrutura real primeiro (espinha, articulação da asa como braço,
  `rules/50`, `rules/52`), depois a membrana/pele.
- Silhueta por conjunto: criaturas do mesmo grupo devem diferir em forma dominante e
  distribuição de massa (`rules/54` regra 16).

---

## 4. Perspectiva top-down estilo Tibia e direções

### 4.1 Como construir cada vista (câmera fixa ≈ 45°)
- **S (frente)**: face voltada para baixo da tela, **topo da cabeça e do dorso visíveis**; pernas
  curtas e parcialmente escondidas sob o corpo; asas/galhadas abertas para cima e para os lados.
- **N (costas)**: mesmo contorno geral da S, mesma altura e linha de base; dorso, nuca, cauda e
  topo; **nenhum olho/boca**. Derive da S: copie, apague o rosto, estenda o padrão do dorso.
- **E (direita)**: perfil com o dorso visto um pouco de cima (a linha superior do corpo é uma
  faixa, não uma linha); só um olho, colado à borda frontal; pernas próximas e distantes
  separadas por tom (a distante 1 passo mais escura).
- **W**: espelho de E se permitido (§4.4), senão desenho próprio.
- Ordem de sobreposição: pés atrás das pernas, pernas atrás do tronco, tronco atrás da cabeça;
  na N, cabeça atrás do dorso.
- **Linhas compartilhadas** (`rules/37` regra 3): topo da cabeça, olhos, base do pescoço, dorso,
  linha de base — mesmas linhas de pixel em todas as direções. Só as larguras mudam.
- Face muda, contorno da cabeça não: entre S e E, o bloco do rosto se desloca 3–5 px; o contorno
  do crânio/cabelo permanece.

### 4.2 Guias de construção
Antes de desenhar qualquer direção, crie uma camada de guias (linhas horizontais nos marcos
acima e a linha de base em y = H−1/H−2; linha vertical da âncora em x = W−32). No Aseprite:
camada `guides` travada (`rules/37` procedimento 2); em código: desenhe numa `P.Buf` separada
e só junte na prévia.

### 4.3 Ordem de trabalho
S (vista-herói) → aprovação → N → E → W → aprovação do conjunto parado → animações. Compare as
quatro vistas lado a lado em 1× e ampliado; altura, linha de base e centro de massa iguais.

### 4.4 Espelhamento E → W
1. Verifique assimetrias (cicatriz, marca, treinador, item, chifre quebrado).
2. `OPS mirror sheet.png sheet_w.png --cell 96` (mantém o intervalo horizontal; reproduz o
   Tropius) ou `--shift N` (espelho da célula inteira deslocado; `--shift 2` reproduz o Steelix).
3. Corrija à mão as assimetrias; decida se a luz espelhada é aceitável (as referências aceitam).
4. `QA` e confira âncora e linha de base.
5. Registre em `notes.md`: "W = espelho de E (modo, deslocamento), retoques: …".

### 4.5 Diagonais (só quando pedidas)
Desenhe SE e NE como giros reais de ¾ (tronco gira, olhos deslocados, NE só uma fatia de
bochecha); SW/NW espelhados com as mesmas regras de §4.4. Nunca rotacione pixels por algoritmo
(`rules/75`). Ordem na folha a combinar com o motor; sugestão: N, NE, E, SE, S, SW, W, NW.

---

## 5. Animação de sprites

### 5.1 Técnicas (escolha por tipo de parte)
| Parte | Técnica | Ferramenta |
|---|---|---|
| Articulações (pernas, asas, cabeça, braços) | rig de ossos sobre o sprite-base limpo | `P.Rig` + `P.ruler` + `rig.ownerMap()` |
| Corpo longo (serpente, cauda, Steelix, Milotic) | curvar ao longo da espinha | `P.bend(buf, sprite, rest, pose)` + `P.wave` |
| Pequenas mudanças (piscar, boca, chama da cauda) | patch de frame | pxl `frame(grid(x, y, ...))` ou Aseprite `draw grid` |
| Partículas (Steelix) | sistema separado em camada própria | código (`P.Flow`, pontos com `P.rng`) |

Ossos: leia as coordenadas de juntas no `P.ruler(sprite, 6, { step: 8 })`; nunca chute. Confira
`rig.ownerMap()` + `rig.legend()` antes de animar. Em sprites < 64 px ou giros grandes, aplique
o rig na imagem de tamanho cheio e reduza cada frame depois, com a paleta do 1º frame
(`P.quantize(frame, n, { palette })` + `P.resize(..., { mode: true })`). Movimento com
`P.ease`, nunca velocidade constante.

### 5.2 Frames e tempos de referência
O padrão das referências é **3 fases por direção**. Valores abaixo são o ponto de partida
(`rules/41`, `rules/44`, `rules/47`); confirmar com o motor.

| Animação | Fases | Tempo por fase | Notas |
|---|---|---|---|
| Idle | 3 (A–B–A') ou 4 | 200–400 ms, extremos 2× mais longos | respiração 1 px no tronco; asas/cauda 1 frame atrasadas; pés plantados; ≥ 32 px sempre respira |
| Walk | 3 (passo A, passagem, passo B) | 100–200 ms; casar com a velocidade no tile | cabeça 1 px abaixo nos passos; perna de trás encurta 1 px; voadores: batida de asa + bob 1–2 px |
| Attack | 3–5 | antecipação 120–400 ms (inimigo telegrafa), golpe 50–80 ms, segurar acerto 100–150 ms, recuperação maior que o golpe | antecipação no sentido oposto (≥ 2–3 px em 32 px) |
| Special Attack | 4–8 | como Attack + carga | efeito em camada/folha separada (§10) |
| Hit | 2–3 | 1º frame mais forte, 50–100 ms; volta em 2–3 frames | recuo 2–4 px; flash branco 1–2 frames é feito pelo motor ou frame próprio |
| Death | 4–8 | final segurado 200–300 ms | impacto → desiste → cai → quica 1 px → repousa |

### 5.3 Checagens de animação
- Folha numerada (`P.sheet` com rótulos) + último frame ao lado do primeiro.
- `QA`: base ±1 px, massa ≤ 8 %, paleta idêntica.
- Diferença entre frames por região (Codixel "Motion speed"): área calma que muda > 20 % dos
  pixels por frame está rápida demais.
- Rosto idêntico entre frames (exceto piscar). Nada de textura/dither em área que se move.

---

## 6. Spritesheets e organização de frames

- Uma folha por animação: colunas N, E, S, W; linhas = fases; células contíguas, 0 px de
  espaçamento; mesmo tamanho de célula em todas as animações da criatura.
- Montagem: desenhe cada frame numa `P.Buf(C, C)` já ancorada (base e x = C−32), e junte com
  `P.pack(frames, { cols: 4, pad: 0 })` na ordem linha a linha (fase 1: N,E,S,W; fase 2: …).
  `P.sheet` é só para prévia (tem rótulos e xadrez), nunca para o jogo.
- Metadados `export/<dex>_<nome>_<anim>_<C>.json`:
```json
{ "creature": "tropius", "dex": 357, "anim": "walk", "cell": 96,
  "columns": ["N", "E", "S", "W"], "phases": 3, "durations_ms": [150, 150, 150],
  "loop": "pingpong", "anchor": { "x": 64, "y": 95 }, "mirror": "W = E espelhado (bbox)" }
```
- pxl gera folha + JSON estilo TexturePacker (`sheet(...)`) e `.tres` do Godot (`--godot`) se
  o motor for Godot.

---

## 7. Paletas de cores e iluminação

- **Rampas com hue shift**: `P.hueRamp(n, { hue, shift: 40–60, sat, light })` ou, a partir das
  cores da referência, `P.hueRampFrom(cores, n)`; no pxl, `shades("1234", "#cor")`. Escuros vão
  para azul/roxo, claros para amarelo/laranja, saturação máxima no meio da rampa.
- Rampa de 4–6 tons por material; tom mais claro de material médio longe do branco.
- Use quase toda a rampa no objeto: nenhuma cor > 50 % da área (`P.colorCount`).
- Contraste mínimo de 2 passos entre membros e tronco (separa partes em movimento, `rules/47` regra 14).
- **Paleta mestre por criatura**, fixa para todos os frames e direções; recolor (shiny) = troca
  de rampa inteira (pxl `swap`, Aseprite `recolor replace`).
- Luz única do projeto: **de cima, levemente da esquerda**. Topo de cabeça, dorso, asas e
  galhadas recebem os tons claros; barriga, parte de baixo e lado direito, os escuros.

---

## 8. Técnicas de sombreamento

1. Decida para cada parte: **plana e fina** (folha, membrana de asa, nadadeira, pétala) ou
   **volumosa** (corpo, cabeça, pedra, metal).
2. Volumes: luz direcional de cima-esquerda (`P.solid` com `light`, ou pxl `light`/`shade`
   por região). **Proibido pillow shading** (claro no meio, escuro em toda a volta); `PXL lint`
   detecta.
3. Planos: tons pela estrutura (base escura → ponta clara, nervuras 1 passo mais escuras,
   sombra onde uma parte cobre outra), nunca domo.
4. Faixas planas de cor; dither só numa faixa estreita onde duas faixas se encontram
   (`P.band`, `P.field`); nada de dither em área inteira nem em área animada.
5. Materiais: metal (Steelix) = contraste alto, reflexos estreitos e duros, tons frios;
   folhas (Tropius) = verde com hue shift, nervuras; pelo = clusters na direção do pelo;
   escamas/água (Milotic) = brilho especular pequeno + rampa fria (`rules/22`, `rules/23`).
6. Oclusão de contato: 1 passo mais escuro onde partes se tocam (pescoço/tronco, asa/corpo).

---

## 9. Contorno e separação de volumes

- Contorno externo de 1 px (`P.outline` ou, preferido, `P.selout(buf, lit, shade)` com cores
  da própria rampa; pxl `selout: "k"`). Aplique **depois** do rig/animação: o contorno cresce o
  buffer em 1 px por lado (ajuste a âncora).
- Contorno escuro dominante (≥ 60 % da borda): preto ou quase-preto tingido da cor do material.
  Lado iluminado pode usar um tom escuro da rampa em vez de preto (padrão Steelix).
- Rim light opcional: `P.selout(P.rimLight(buf, ramp), lit, shade)` — rim antes do contorno.
- Linhas internas separam volumes que se sobrepõem (asa sobre corpo, perna da frente sobre a de
  trás): tom mais escuro da rampa da parte **de trás**, nunca preto puro dentro do corpo.
- Em ≤ 24 px, contorne só a silhueta externa e separe partes internas por cor (`rules/30` regra 10).
- Sem halos: não escureça a área em volta de uma linha interna.

---

## 10. Criação de efeitos visuais

- Efeitos ficam em **camada/folha própria**, nunca fundidos no sprite da criatura (exceto
  partículas que fazem parte do design, como os cristais do Steelix, que ainda assim ficam em
  camada separada no editável).
- Base em código (Codixel §4): valor por pixel (calor, densidade, brilho) vindo de ruído que se
  move no tempo → rampa escura→clara terminando em branco só no núcleo → faixas planas com dither
  só nas bordas → poucas partículas.
- Prontos no `core/pixel.js`: `P.Flame`, `P.Smoke`, `P.Breath` (sopro de fogo), `P.HellFire`,
  `P.novaSmoke` (explosão), `P.volley`/`P.beams` (raios); `P.Flow` para criar novos (água,
  aura psíquica, vapor). Sempre passe `cols` da paleta do projeto.
- Loop perfeito: `P.loopNoise`; compare último e primeiro frame.
- Efeitos por tipo de Pokémon (proposta de biblioteca): fogo, água, elétrico, planta, psíquico,
  gelo, sombra; cada um com paleta e folha próprias, reutilizados por todas as criaturas.

---

## 11. Otimização e exportação para jogos

- **PNG RGBA**, alpha só 0/255, 1×, sem metadados: `convert in.png -strip out.png`.
- Variante cor-chave se o cliente exigir: `OPS to-key in.png out_magenta.png` (e o inverso
  `OPS to-alpha`). Ida e volta validadas sem perda.
- Prévias: GIF com `P.gif(frames, { delay, scale: 3 })`; GIF não tem alpha parcial, então
  preencha o fundo; para loops longos, MP4 com ffmpeg.
- Folhas por animação, células contíguas; se o motor preferir atlas único, empacotar por
  criatura mantendo a ordem N,E,S,W.
- Editável `.aseprite`: via Aseprite (quando instalado: `--save-as`) ou export `.aseprite` do
  Pixelwright (camadas, tags, cels vinculados). Mantenha também o script `src/<nome>.js`, que
  regenera tudo.
- Nada de pixels fora da célula: o `OPS mirror` avisa quando a arte sai da célula; o `QA` avisa
  quando a arte encosta na borda superior/esquerda.

---

## 12. Automação de tarefas com Aseprite

**Situação em 2026-12-11**: o executável do Aseprite não está no contêiner; tudo abaixo vale
quando houver um Aseprite conectado (máquina do usuário com a extensão, ou modo headless).

**Via MCP aseprite-ai-artist** (`docs/TOOLS.md`): `preflight` primeiro (nunca editar arquivo em
disco se o Aseprite não estiver conectado) → `sprite_manage new` (célula × 4 colunas) →
`palette set`/`ramp` (paleta mestre travada) → `layer create` (guides, corpo, asas, treinador,
efeitos) → `draw` kind `grid` para escrever pixels como texto e `look ascii` para ler de volta →
`frame add` + `cel move/tween/oscillate` para animar → `tag create` por animação/direção →
`look filmstrip` para revisar (o modelo só vê o 1º frame de GIF) → `validate` (paleta, órfãos,
contorno, bandas, AA, animação) → `export spritesheet` (PNG + JSON).

**Via CLI (lote)**, quando o Aseprite estiver instalado:
```sh
aseprite -b criatura.aseprite --sheet export/criatura.png --data export/criatura.json \
         --sheet-type rows --format json-array --list-tags
aseprite -b criatura.aseprite --scale 4 --save-as preview/criatura.gif
aseprite -b --script tools/<script>.lua          # automação Lua
```
Gotchas registrados no `aseprite-ai-artist/AGENTS.md`: `json.decode` devolve userdata; toda
mutação dentro de `app.transaction`; tile 0 é reservado em tilemaps.

**Sem Aseprite**: o mesmo fluxo roda com Codixel + pxl + `tools/*.py` (texto → PNG → QA), que é
o caminho padrão atual neste contêiner.

---

## 13. Controle de qualidade (procedimento)

1. `QA export/<arquivo>.png --cell C --max-colors N --preview preview/qa.png`
   (e `--key ff00ff` se o arquivo usar cor-chave).
2. `PXL lint` no `.px.js` quando a arte for feita em pxl (pillow shading, jaggies, órfãos).
3. Olhar a prévia ampliada **e** em 1×, lado a lado com a referência oficial na mesma escala.
4. Responder por escrito: perspectiva, identidade, anatomia entre direções, luz, clusters,
   detalhe, silhueta, consistência de frames, loop, alpha, prontidão para o motor.
5. Escrever os 3 piores problemas vistos; corrigir; repetir até não achar mais nenhum.
6. Comparar com a versão anterior (a correção não pode ter perdido algo bom).

Validação das ferramentas (2026-12-11): `qa_sheet.py` nas três referências PNG — 0 alpha
parcial, 0 órfãos, âncora S em x = W−32 ± 1,2 px; `sheet_ops.py mirror` reproduz o W do Steelix
(`--shift 2`, 3/3 fases) e do Tropius (padrão, fases 2–3) com 0 px de diferença;
`to-key`/`to-alpha` ida e volta sem perda.

---

## 14. Registro de decisões e pendências

| Data | Decisão / pendência | Estado |
|---|---|---|
| 2026-12-11 | Grade N,E,S,W × fases, células múltiplas de 32, âncora x = W−32, base na última linha | Medido nas referências |
| 2026-12-11 | Espelho E→W permitido com reancoragem e revisão de assimetrias | Medido nas referências |
| 2026-12-11 | Orçamento de cores 24/40/48 (+12 treinador) | Calibrado; Tropius (168) fica como exceção não seguida |
| 2026-12-11 | Luz de cima, levemente da esquerda | Medido (luminância) |
| — | Motor/cliente (OTClient/.spr? Godot? outro) e formato final (alpha ou magenta) | **Pendente — usuário** |
| — | Tabela classe de tamanho → célula (§3) | **Pendente — usuário** |
| — | Quais animações além de walk (Tibia nativo só tem andar/parado) e tempos | **Pendente — usuário** |
| — | 4 ou 8 direções | **Pendente — usuário** (referências: 4) |
| — | Repositório de produção dedicado | **Pendente — usuário** |
