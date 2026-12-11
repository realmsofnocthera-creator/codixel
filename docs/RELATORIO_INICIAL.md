# Relatório inicial — pipeline Pokémon Tibia Style (2026-12-11)

## 1. O que foi analisado

| Repositório | O que é | O que aproveitamos | Limites |
|---|---|---|---|
| **codixel** | Skill de método + biblioteca JS (`core/pixel.js`, 105 funções) | Fluxo referência → pixels; remoção de fundo, quantização, limpeza de órfãos e silhueta; rampas com hue shift; dither só em bordas de faixa; contorno seletivo e rim light; **rig de ossos** e **bend de espinha** para animar; efeitos (chama, fumaça, sopro, raios); folha de prévia, GIF e pack de spritesheet; checagens numéricas | Não tem conceito de direções/perspectiva Tibia nem exporta `.aseprite` |
| **pxl** | DSL de pixel art em texto (`.px.js`) → PNG, spritesheet + JSON, GIF, Godot | `trace` (PNG → arte editável em texto), `ascii`, `lint` (órfãos, jaggies, pillow shading, excesso de cores), `shades()`/`selout`, frames como patches, visualizador ao vivo com anotação | Feito para cenas/objetos; personagens complexos dependem de redesenho manual |
| **aseprite-ai-artist** | Servidor MCP + extensão Lua para controlar o Aseprite, 14 skills, 4 agentes, **62 regras de ofício** com templates | Regras com números para perspectiva top-down (`37`, `47`), proporções (`30`), monstros (`54`), idle (`41`), ataques (`44`), rotação (`75`), sinais de arte gerada (`92`); fluxo grid-loop; tools de revisão (`look filmstrip/compare`, `validate`) | **Exige o Aseprite rodando**; o executável não está neste contêiner |

Smoke-tests feitos aqui: Codixel (Node 22) ✅, pxl `build`/`lint` ✅, Python + Pillow + numpy,
ImageMagick e ffmpeg ✅, Aseprite ❌. O conector **Pixelwright** desta sessão oferece um estúdio de
pixel art com export `.aseprite` (camadas, tags) e spritesheets — rota possível para os
editáveis, sujeita ao plano da conta.

## 2. Padrões estabelecidos (medidos nas suas referências)

- **Grade**: colunas **N, E, S, W**; linhas = fases (3); células quadradas **múltiplas de 32**
  (64 e 96 nas referências); células contíguas.
- **Âncora**: base na última/penúltima linha; vista S com o contato no chão em **x = W − 32**
  (Tropius 64,5 · Steelix 65,2 · Xerneas 32,0).
- **Espelhamento**: as referências espelham E→W (Steelix exato com +2 px; Tropius com
  reposicionamento; Xerneas com retoques) → permitido com reancoragem e revisão.
- **Luz**: de cima, levemente da esquerda (metade superior mais clara em todas as vistas).
- **Contorno**: 1 px, 65–97 % da borda escura (preto ou quase-preto tingido; seletivo no Steelix).
- **Paleta**: 35–51 cores por frame nas referências limpas → orçamento por folha 24/40/48 (+12
  com treinador). O Tropius (168 cores, 13 pares quase duplicados) é seguido na forma e
  perspectiva, mas **não** na paleta.
- **Perspectiva oficial**: `ref_tropius_96.png` e `ref_xerneas_64.png`.
- **Fundo**: PNG RGBA com alpha real; magenta só como variante de exportação.

Tudo está em `CLAUDE.md` (regras), `SKILLS.md` (procedimentos) e
`references/style/README.md` (medições reproduzíveis).

## 3. Ferramentas criadas

- `tools/qa_sheet.py` — QA da folha: grade, alpha parcial, paleta e quase-duplicatas, órfãos,
  contorno, base por frame e direção, massa entre frames, âncora, borda cortada, espelho E/W,
  prévia ampliada com grade de tiles.
- `tools/sheet_ops.py` — espelho E→W com reposicionamento (reproduz as referências com 0 px de
  diferença), cor-chave ↔ alpha real sem perda.

O QA já achou pontos reais nas referências: o cabelo do treinador do Steelix encosta na borda
superior da célula (fase 2, N) e a base do Steelix varia 3–4 px entre fases.

## 4. Fluxo de trabalho

Referência do usuário → ficha de design (`notes.md`) → sprite-base S → QA + revisão →
**aprovação** → N, E, W → **aprovação** → animações uma a uma (rig/bend/patches) → QA frame a
frame → folhas finais + JSON + editável → atualizar documentação. Prévias primeiro, arquivos de
jogo só depois do "aprovado".

## 5. Limitações e riscos

1. **Aseprite indisponível no contêiner**: sem MCP do Aseprite e sem `.aseprite` gerado pelo
   próprio Aseprite. Alternativas: Pixelwright (export `.aseprite`), ou conectar o Aseprite da sua
   máquina com a extensão aseprite-ai-artist.
2. **Mudança de perspectiva é o passo mais difícil**: arte oficial de Pokémon é frontal/lateral;
   não existe conversão automática para o top-down Tibia. Funciona bem quando a referência já é
   top-down (como as que você mandou); a partir de arte oficial, exige montagem por volumes +
   redesenho manual na grade e mais rodadas de aprovação.
3. **Animação a partir de sprite pequeno** gera serrilhado ao girar partes; o rig deve ser feito em
   tamanho maior e reduzido por frame com paleta fixa.
4. **Direitos**: Pokémon é propriedade de terceiros; se o jogo for publicado ou monetizado, isso é
   uma decisão sua.
5. **Escala**: centenas de criaturas exigem um repositório dedicado (este repo é o skill Codixel).

## 6. Perguntas para começar

1. Qual motor/cliente? (OTClient com `.spr/.dat` via Object Builder, Godot, outro) e formato final
   (alpha real ou magenta)?
2. Confirma a tabela de tamanho: pequeno 32, médio 64, grande/montaria 96?
3. Além do andar (3 fases), quais animações por criatura e em que formato (folhas separadas)?
4. 4 direções (como as referências) ou 8?
5. Posso criar um repositório privado dedicado à produção dos sprites?
6. Qual a primeira criatura e qual referência dela?
