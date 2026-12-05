# PulsoAR: RCP e desfibrilador (DEA) guiados em WebAR

Aplicação web de realidade aumentada para **treinamento em suporte básico de vida**. Ela roda no navegador, sem instalar nada. Sobre um manequim real (ou virtual) aparecem as mãos do socorrista, o DEA, as pás e o cabo, todos em 3D. A cena também mostra miras de posicionamento, trajetórias em arco, um metrônomo de compressões e alertas de segurança.

**Área escolhida:** saúde (primeiros socorros / parada cardiorrespiratória).

> Ferramenta educacional. Não substitui um curso presencial de SBV/BLS. Em uma emergência real, ligue **192 (SAMU)** ou **193 (Bombeiros)**.

---

## Requisitos atendidos

| Requisito | Como foi implementado |
|---|---|
| Aplicação web acessível por navegador, sem instalação | Um único `index.html` (HTML + CSS + JavaScript com ES Modules). Three.js r169 carregado por CDN (import map). |
| WebAR | **WebXR `immersive-ar` + `hit-test`**: detecta o piso e fixa a cena ao lado do manequim real, já girada para o socorrista. Alternativa **câmera ao vivo** (`getUserMedia`) para iPhone e aparelhos sem WebXR. **Simulação 3D** para desktop. |
| Modelos 3D otimizados (.glb) | `models/treinador-rcp-dea.glb`: 124 KB, ~5,3 mil triângulos, 6 peças como nós separados (**várias primitivas/materiais por peça**), materiais PBR, índices `uint16`. Aceita também **qualquer .glb** do usuário. |
| Setas direcionais | **Trajetória em arco** (pontos animados + ponta de seta) da posição inicial até o encaixe; **mira-alvo** giratória no destino; **seta dupla sobe/desce** nas compressões; **indicador "Vítima"** na borda da tela quando a cena sai do campo de visão. |
| Animações de montagem | Cada peça percorre uma curva de Bézier com *easing* e giro de assentamento, em loop, com brilho. Peças futuras aparecem como prévia translúcida. As mãos comprimem o tórax 5 cm **no compasso do metrônomo** (110/min). No choque: clarão na tela, tranco do manequim, botão de choque pulsando e ECG animado. |
| Alertas visuais | Três níveis (perigo, atenção, informação): cartão de alerta com tarja colorida, **selo 3D** ao lado da peça, **zona de afastamento** tracejada e pulsante no piso durante análise e choque, e vibração do celular nos alertas de perigo. |
| Integração HTML/JS + Three.js | Three.js (`GLTFLoader`, `OrbitControls`, `RoomEnvironment`, sombras, *tone mapping*, *sprites* desenhados em canvas), WebXR Device API, DOM Overlay API, MediaDevices API, **Web Audio API** (metrônomo e som do choque), **Web Speech API** (narração em pt-BR) e Vibration API. |

## Recursos extras

- **Modo prática de ritmo:** nas etapas de compressão, toque no botão (ou aperte Espaço) no ritmo. O app calcula as compressões por minuto, mostra um medidor com a faixa ideal (100 a 120) e diz "mais rápido", "ritmo ideal" ou "mais devagar". Ele também conta os ciclos de 30.
- **Metrônomo a 110/min**, com acento a cada 30 batidas e indicador pulsante no HUD.
- **Narração por voz** de cada etapa (botão de alto-falante), útil quando as mãos estão ocupadas.
- **Cronômetro do atendimento** no topo da tela.
- **Roteiro clicável** com as 12 etapas e a cor do nível de alerta de cada uma. Cada etapa traz um "Por quê?" explicando o motivo do passo.
- **Câmera lenta** para estudar as animações e **escala** ajustável.
- Monitor de **ECG flutuante** (fibrilação ventricular → choque aplicado), contagem regressiva de 10 s na avaliação e cartão "192" ao chamar ajuda.

## Roteiro demonstrado (12 etapas)

1. Garanta a segurança da cena (varredura em volta da vítima)
2. Avalie a vítima (contagem de 10 s)
3. Chame ajuda e peça um DEA: 192
4. Posicione as mãos
5. Comprima forte e rápido (metrônomo + prática de ritmo)
6. Ligue o DEA ao lado da vítima
7. Cole a pá 1 (abaixo da clavícula direita)
8. Cole a pá 2 (lateral esquerda, abaixo da axila)
9. Conecte o cabo das pás
10. Afaste-se: análise do ritmo (zona de afastamento + ECG)
11. Choque indicado
12. Retome a RCP imediatamente

Nas etapas 6 a 9, as compressões continuam em segundo plano, como acontece quando há um segundo socorrista preparando o DEA. Nas etapas 10 e 11, as mãos saem da vítima.

Ao carregar um `.glb` próprio, as etapas são **geradas automaticamente** a partir dos nós de primeiro nível do arquivo.

---

## Como executar

WebXR e câmera **exigem HTTPS** (ou `localhost`).

### Opção 1: GitHub Pages (recomendado para apresentar)
1. Crie um repositório e envie `index.html` e a pasta `models/`.
2. Em *Settings → Pages*, publique a branch `main`.
3. Abra `https://<usuario>.github.io/<repo>/` no celular.

Netlify Drop, Vercel e Cloudflare Pages também funcionam (basta arrastar a pasta).

### Opção 2: localmente
```bash
python3 -m http.server 8080
# desktop: http://localhost:8080
```
Para abrir no celular pela rede local é preciso HTTPS. Use um túnel: `npx localtunnel --port 8080`, `ngrok http 8080` ou `cloudflared tunnel --url http://localhost:8080`.

### Compatibilidade

| Dispositivo | Modo recomendado |
|---|---|
| Android + Chrome (com Google Play Services for AR) | AR no ambiente (WebXR) |
| iPhone / iPad (Safari) | Câmera ao vivo (o Safari ainda não oferece WebXR AR) |
| Desktop | Simulação 3D (com foto ou vídeo do manequim real como fundo, se quiser) |

## Uso

- **AR no ambiente:** aponte o celular para o chão perto do manequim. Quando o alvo verde aparecer, toque para posicionar; toque de novo para reposicionar.
- **Câmera ao vivo:** arraste para girar, arraste na vertical para subir ou descer e use a pinça para mudar a escala.
- **Painel:** Voltar / Repetir / Avançar, roteiro clicável, *Prévia das peças*, *Câmera lenta*, escala (−/+) e *Foto de fundo* (modo 3D).
- **HUD:** narração por voz, metrônomo, cronômetro, Sair.
- **Teclado (desktop):** ← → navegam pelas etapas; Espaço = toque de compressão.

## Arquitetura

```
index.html                    interface + lógica (ES Module) + cópia embutida do .glb
models/treinador-rcp-dea.glb  modelo 3D otimizado
tools/make_glb.py             gerador procedural do .glb (Python + NumPy)
tools/embed_glb.py            embute o .glb (base64) no index.html
```

Grafo de cena:
```
scene
 ├─ reticle (anel + cruz do hit-test)
 └─ anchor (pose no mundo real)
     ├─ luz direcional + sombra
     └─ content (escala do usuário)
         ├─ shadowPlane (ShadowMaterial: sombra sobre o piso real)
         ├─ modelWrap → glTF CenaRCP (Manequim, DEA, Pa1, Pa2, Cabo, Maos)
         └─ fx (mira, arco, rótulo, selos, seta dupla, régua, zona, ECG, varredura, contagem, 192)
```

O roteiro é um array de dados (`STEPS`). Cada etapa define `part` (peça que entra), `from` (deslocamento inicial), `act` (ação animada: `scan`, `check`, `call`, `compress`, `analyze`, `shock`), `bg` (ação em segundo plano), `hide` (peças ocultas), `practice` (treino de ritmo), `title`, `text`, `why` e `alert`. Para adaptar a outro protocolo (ex.: RCP pediátrica, engasgo), basta trocar o `.glb` e esse array.

### Modelo 3D

`tools/make_glb.py` gera a cena com o paciente deitado de costas (cabeça em −Z). O lado direito do paciente fica em −X e o socorrista e o DEA, em +X. As pás são posicionadas **sobre a superfície do tórax** (elipsoide) e alinhadas à normal da pele. Cada peça pode ter vários materiais. O app usa os materiais `M_Tela` e `M_Choque` do DEA para piscar a tela durante a análise e acender o botão de choque.

```bash
python3 tools/make_glb.py models/treinador-rcp-dea.glb
python3 tools/embed_glb.py index.html models/treinador-rcp-dea.glb
```

## Otimização de modelos próprios

Para modelos vindos do Blender ou de escaneamento 3D:

```bash
npm i -g @gltf-transform/cli
gltf-transform optimize entrada.glb saida.glb --compress meshopt --texture-compress webp
```

Metas para celular: < 5 MB, < 100 mil triângulos, texturas ≤ 2048 px.

## Referências do conteúdo

As orientações seguem as recomendações gerais de RCP para adultos leigos: compressões de 100 a 120/min com 5 a 6 cm de profundidade e retorno total do tórax, relação 30:2 para socorristas treinados ou compressões contínuas para não treinados, uso do DEA assim que disponível com pás em posição anterolateral e ninguém tocando a vítima durante análise e choque.

## Possíveis evoluções

- Rastreamento por imagem (MindAR ou WebXR Image Tracking) com um marcador no peito do manequim, para ancorar as pás exatamente sobre ele.
- Sensor de profundidade real usando o acelerômetro do celular apoiado sobre as mãos.
- Relatório do treino (ritmo médio, tempo até o choque) exportado em PDF para o instrutor.
- Protocolos pediátricos e de engasgo (manobra de Heimlich).
