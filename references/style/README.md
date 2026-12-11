# Referências visuais oficiais — Pokémon Tibia Style

Arquivos enviados pelo diretor do projeto em 2026-12-11. São o **padrão visual e técnico** de
todas as criaturas. Toda decisão de perspectiva, escala, grade e acabamento é comparada com eles.
Medições feitas com `tools/qa_sheet.py` e scripts de análise (PIL/numpy) sobre os arquivos originais.

| Arquivo | Uso como referência | Formato |
|---|---|---|
| `ref_tropius_96.png` | **Perspectiva oficial nº 1** (criatura natural, asas, bípede) | 384×288, 4×3 células de 96×96, 1× |
| `ref_xerneas_64.png` | **Perspectiva oficial nº 2** (quadrúpede alto, galhada) e acabamento de contorno | 256×192, 4×3 células de 64×64, 1× |
| `ref_steelix_rider_96.png` | Montaria com treinador, corpo serpentiforme, partículas | 384×288, 4×3 células de 96×96, 1× |
| `ref_milotic_screenshot.png` | Só leitura visual (captura ampliada, fundo escuro) — serpente aquática | 785×610, ampliada, não é 1× |
| `ref_noivern_lowres.jpg` | Só leitura visual (JPG com compressão) — voador com asas abertas | 196×98, JPG |

Os dois últimos **não** servem para medir pixels (compressão/ampliação); servem para silhueta,
pose e cor.

## O que as referências estabelecem (medido)

### Grade e enquadramento
- **Colunas = direções na ordem N, E, S, W** (padrão Tibia). Confirmado: coluna 1 mostra as
  costas, coluna 2 olha para a direita, coluna 3 mostra a face, coluna 4 olha para a esquerda.
- **Linhas = fases de animação** (3 por direção nas quatro folhas).
- **Células quadradas múltiplas do tile de 32 px**: 64×64 (2×2 tiles) e 96×96 (3×3 tiles).
- **Sem espaçamento entre células** (as células são contíguas; a margem fica dentro da célula).
- **Pixel 1×**: as folhas PNG não são ampliações (teste de blocos 2× e 3× falhou, como deve).

### Âncora (ponto de apoio no chão)
- **Base**: os pés/corpo tocam a **última ou penúltima linha** da célula (y = H−1 ou H−2).
- **Horizontal**: na vista S, o centro do contato com o chão fica em **x = W − 32**
  (Tropius 64,5 ; Steelix 65,2 ; Xerneas 32,0). Ou seja, a criatura se apoia sobre a
  borda esquerda do tile inferior-direito, crescendo para cima e para a esquerda.

### Espelhamento
- **Steelix**: W é o **espelho exato** de E (deslocado 2 px para reancorar).
- **Tropius**: W é espelho de E nas fases 2 e 3 (deslocado 18–20 px para reancorar).
- **Xerneas**: W ≈ espelho de E com 56–239 px retocados.
- Conclusão: espelhar E→W é **aceito pelo estilo**, inclusive com a luz espelhada, desde que a
  criatura seja reposicionada sobre a âncora e as assimetrias sejam revisadas.

### Paleta e contorno
- Cores por frame: Xerneas 35–39, Steelix+treinador 42–51, Tropius 105–152.
- Cores por folha: Xerneas 41, Steelix 57, Tropius 168.
- Contorno externo escuro: Xerneas 97 % (preto puro), Tropius 86 % (quase-preto tingido de
  verde/vermelho), Steelix 65 % (preto + azul-acinzentado escuro como contorno seletivo).
- 0 pixels órfãos e 0 alpha parcial nas três folhas PNG.
- **Tropius está acima do orçamento de cores** (168, com 13 pares quase duplicados): adotamos
  sua *forma e perspectiva*, mas o orçamento de paleta segue Xerneas/Steelix (≤ 48).

### Luz
- Luminância média: metade superior mais clara que a inferior (Tropius 138/126, Steelix 171/164
  na vista S); esquerda ≈ direita, levemente mais clara à esquerda. Luz **de cima, levemente
  da esquerda** — sombra embaixo e à direita.

### Perspectiva (leitura visual)
- Câmera fixa ≈ 45° acima, estilo Tibia: na vista S vê-se a face **e o topo** da cabeça/dorso;
  na N, as costas e o topo, sem face; em E/W, perfil com o dorso visível.
- Membros inferiores e pés ficam escondidos/encurtados sob o corpo; asas e galhadas se abrem
  para cima e para os lados ocupando a área livre da célula.
- Treinador montado (Steelix): sprite humano chibi ~20 px, sentado no topo da cabeça, seguindo
  a mesma perspectiva.

### Animação
- Tropius: fase 1 ≈ fase 3 (≈ 50 px de diferença) e fase 2 distinta → ciclo **A–B–A'**.
- Steelix/Xerneas: três fases distintas (≈ 900–3 900 px mudados entre fases).
- Massa opaca varia 1–7 % entre fases (Steelix S chega a 12 % por causa das partículas).

Reprodução das medições:

```sh
python3 tools/qa_sheet.py references/style/ref_tropius_96.png --cell 96 --key ff00ff
python3 tools/qa_sheet.py references/style/ref_xerneas_64.png --cell 64 --key ff00ff
python3 tools/qa_sheet.py references/style/ref_steelix_rider_96.png --cell 96 --key ff00ff
```
