<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Un modelo de intelixencia artificial traduciu esta páxina a partir do [README en inglés](../README.md). Aínda non a revisou ningunha persoa que teña o galego como lingua materna. A versión de referencia é a inglesa. Se sabes galego, podes [corrixir a tradución](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Revisar solicitudes de incorporación](../examples/pr-review/) · [Probar a demostración interactiva](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproducir o caso ou achegar un propio](../examples/maintenance/#replay-a-business-rule)

Aquí atoparás unha selección de repositorios que che axudan a evitar que a IA xere contidos xenéricos. A partir deles preparamos unhas guías breves para axentes (skills) e unha ferramenta que puntúa o teu traballo para comprobar se as guías funcionan.

O índice abrangue a redacción, a documentación, o código, o deseño de interfaces, os kits que usan os axentes para crealas, a publicación de aplicacións, os gráficos, as presentacións, as imaxes, o vídeo e o estilo das respostas dos axentes. Tamén inclúe ferramentas para medir a presenza de contidos xenéricos ou protexerse deles.

## O índice

Cada área ten unha páxina en inglés con todas as entradas. En cada unha explicamos para que serve o proxecto e que nos parece. Incluímos os proxectos coñecidos mesmo cando a nosa valoración é desfavorable.

- [Redacción](../index/writing.md)
- [Documentación](../index/docs.md)
- [Código](../index/code.md)
- [Deseño de interfaces](../index/design.md)
- [Kits de interface e sistemas de deseño](../index/ui-kits.md)
- [Publicación e lanzamento](../index/shipping.md)
- [Gráficos e diagramas](../index/dataviz.md)
- [Diapositivas](../index/slides.md)
- [Imaxes](../index/images.md)
- [Vídeo e animación](../index/video.md)
- [Estilo das respostas dos axentes](../index/chat-style.md)
- [Medición](../index/measurement.md)
- [Defensas](../index/defences.md)

Na [presentación do índice](../index/README.md) explicamos como ler unha entrada e como escollemos os proxectos.

## Como usar as guías

As guías están escritas en inglés. Un axente pode seguilas, escriba na lingua que escriba.

| Guía | Úsaa para |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | redactar ou editar textos que vai ler a xente |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | escribir, modificar ou revisar código |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | escribir ou revisar documentación para desenvolvedores |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | deseñar ou crear unha páxina web, unha pantalla dunha aplicación ou un compoñente |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | desenvolver unha aplicación para usuarios reais ou decidir se está lista para publicala |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | crear ou revisar un gráfico ou un diagrama |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | redactar ou montar unha presentación de diapositivas |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | responder nun chat ou nunha sesión cun axente |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | escribir instrucións para un modelo que xera imaxes, debuxar con código ou revisar unha imaxe xerada |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | crear un vídeo ou unha película de animación con código ou dándolle instrucións a un modelo que xera vídeo |

Cada guía ocupa un único ficheiro Markdown de menos de 800 palabras. Ao seu carón atoparás as fontes. Cando lle dabamos ao modelo só unha lista de patróns prohibidos, pasaba a usar outros dos seus patróns habituais. Por iso, cada guía comeza por explicar que facer e remata con consellos para non corrixir de máis.

En Claude Code podes instalar todas as guías como un único complemento con esta orde.

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Se usas outro axente, pega o corpo dun ficheiro `SKILL.md` no ficheiro de regras que le o axente. Conserva a liña final de recoñecemento da autoría.

O axente seguirá as instrucións da guía. Le cada unha antes de instalala, tamén as nosas. As nosas non conteñen ordes para executar nin ligazóns externas a este repositorio.

## Como puntuar o teu traballo

```bash
python3 scorer/slop_score.py draft.md
```

Só precisas Python 3.9 ou unha versión posterior. A ferramenta só conta patróns superficiais. Unha puntuación baixa non garante que o traballo sexa bo e ningunha puntuación indica quen escribiu o texto. Hai regras de redacción para o inglés, o castelán e outras 31 linguas. Nas demais só se fan as comprobacións válidas para todas as linguas, como detectar o uso de emojis como títulos. Para engadir regras para unha lingua nova fan falta dúas fontes escritas nesa lingua. Podes colaborar [nesta incidencia](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funcionan as guías?

Probamos cada guía con Claude Sonnet. Para cada petición fixemos tres probas coa guía e outras tres sen ela. Publicamos todas as respostas. Unha puntuación máis baixa indica que o modelo seguiu a guía. Non nos di se os lectores prefiren o resultado. Aínda non fixemos unha comparación a cegas con lectores. Aprendemos máis ao ler as respostas que ao mirar as puntuacións. Sen a guía de redacción, o modelo inventaba datos sempre que a petición non os incluía. Coa guía, deixaba ocos á vista para enchelos despois. A [páxina de avaliacións](../evals/README.md), en inglés, recolle os resultados e as súas limitacións.

## Por que manter un índice en vez de xuntalo todo?

Usar listas longas de regras custa máis e os modelos séguenas con menos rigor. As fontes non sempre coinciden, moitas son copias doutras e as licenzas varían. Por iso incluímos unha ligazón a cada fonte e a nosa valoración. Coas regras nas que coinciden varias fontes independentes elaboramos unha guía breve por área e medimos que cambia ao usala.

Os axentes de Claude leron os materiais baixo a dirección da persoa responsable do proxecto. Non clonaron nin executaron nada. Publicamos as [notas de lectura](../research/). Se atopas unha valoración incorrecta, podes comunicalo como un erro.

## Como colaborar

Agradecemos as achegas en inglés. En [CONTRIBUTING.md](../CONTRIBUTING.md) explicamos como facelas. Podes enviarnos correccións desta tradución en galego.

## Licenzas e autoría

O contido publícase coa licenza [CC BY 4.0](../LICENSE) e o código, coa [Apache 2.0](../LICENSE-CODE). Ambas esixen que se recoñeza a autoría. Se copias, traduces ou adaptas algún material deste proxecto, coloca a seguinte liña nun lugar visible para os lectores. Consérvaa en inglés, tal e como está escrita.

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Os repositorios do índice pertencen aos seus autores e conservan as súas propias licenzas.
