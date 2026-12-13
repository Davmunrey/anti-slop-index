<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, un modelo de IA, ha traducido esta página a partir del [README en inglés](../README.md) y todavía no la ha revisado ningún hablante nativo. La versión en inglés es la de referencia. Si lees español, puedes [corregir la traducción](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Revisar pull requests](../examples/pr-review/) · [Probar la demo interactiva](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproducir el caso o aportar uno propio](../examples/maintenance/#replay-a-business-rule)

La revisión detecta que un cambio en el código vuelve a ofrecer una butaca de cine que ya estaba reservada.

Un índice seleccionado de los repositorios que ayudan a evitar el contenido genérico generado por IA, un conjunto de skills breves destiladas de ellos y una herramienta de puntuación que indica si algo de todo esto funciona.

Abarca la redacción, la documentación, el código, el diseño de interfaces, los kits de interfaz con los que construyen los agentes, la publicación de una aplicación, los gráficos, las presentaciones, las imágenes, el vídeo, el estilo de respuesta de los agentes y las herramientas que miden ese contenido genérico o protegen frente a él.

## El índice

Cada área tiene su propia página, en inglés, con todas las entradas, lo que hace cada una y nuestro veredicto. Un veredicto puede ser crítico, y los proyectos conocidos aparecen en la lista aunque lo sea.

- [Redacción](../index/writing.md)
- [Documentación](../index/docs.md)
- [Código](../index/code.md)
- [Diseño de interfaces](../index/design.md)
- [Kits de interfaz y sistemas de diseño](../index/ui-kits.md)
- [Publicación y lanzamiento](../index/shipping.md)
- [Gráficos y diagramas](../index/dataviz.md)
- [Presentaciones](../index/slides.md)
- [Imágenes](../index/images.md)
- [Vídeo y animación](../index/video.md)
- [Estilo de respuesta de los agentes](../index/chat-style.md)
- [Medición](../index/measurement.md)
- [Defensas](../index/defences.md)

La [página general del índice](../index/README.md) explica cómo se lee una entrada y cómo se eligen.

## Usar las skills

Las skills están escritas en inglés. Un agente puede seguirlas escriba en el idioma que escriba.

| Skill | Úsala cuando |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | escribas o edites textos que van a leer personas |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | escribas, edites o revises código |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | escribas o revises documentación para desarrolladores |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | diseñes o construyas una página web, una pantalla de una aplicación o un componente |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | crees una aplicación que va a llegar a usuarios reales o decidas si está lista |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | hagas o revises un gráfico o un diagrama |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | redactes o montes una presentación |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | respondas en un chat o en una sesión de agente |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | escribas una instrucción para un modelo de generación de imágenes, dibujes una imagen con código o revises una imagen generada |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | hagas un vídeo o una película de animación, con código o dando instrucciones a un modelo de generación de vídeo |

Cada skill es un único archivo Markdown de menos de 800 palabras, con sus fuentes citadas al lado. Las skills anteponen el proceso a la prohibición: una lista de patrones prohibidos, por sí sola, empujaba al modelo hacia su siguiente hábito por defecto, así que cada skill empieza por lo que hay que hacer y termina con salvaguardas para no corregir de más.

En Claude Code, instálalas todas como un plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

En cualquier otro agente, pega el cuerpo de un `SKILL.md` en el archivo de reglas que lee tu agente y conserva la línea de atribución del final.

Una skill es un texto que un agente va a obedecer, así que lee cada una antes de instalarla, también las nuestras. Las nuestras no contienen comandos ni enlaces fuera de este repositorio.

## Puntuar tu trabajo

```bash
python3 scorer/slop_score.py draft.md
```

La herramienta de puntuación necesita Python 3.9 o posterior, y nada más. Cuenta únicamente patrones superficiales: una puntuación baja no significa que el trabajo sea bueno, y ninguna puntuación dice quién escribió un texto. Tiene reglas de redacción para el inglés, el español y otros 31 idiomas. Los textos en cualquier otro idioma reciben solo las comprobaciones que sirven para todos los idiomas, como los emojis usados como encabezados. Las reglas para un idioma nuevo necesitan dos fuentes escritas en ese idioma, y puedes ayudar con ellas en [esta incidencia](https://github.com/Davmunrey/anti-slop-index/issues/11).

## ¿Funciona?

Probamos cada skill en Claude Sonnet, con ella y sin ella, tres veces por instrucción, y publicamos todas las respuestas. Una puntuación más baja muestra que el modelo siguió la skill. No muestra que los lectores prefieran el resultado, y aún no se ha hecho ninguna comparación a ciegas con personas. Leer las respuestas enseñó más que las puntuaciones: sin la skill de redacción, el modelo se inventaba datos cada vez que una instrucción no los daba, y con ella dejaba huecos visibles para rellenar. La [página de evaluaciones](../evals/README.md), en inglés, recoge los resultados y sus límites.

## Por qué un índice y no una gran fusión

Los conjuntos de reglas largos se siguen con menos rigor y cuestan más. Las fuentes se contradicen entre sí, buena parte son copias y las licencias difieren. Por eso el proyecto remite a las fuentes con un veredicto sobre cada una, destila una skill breve por área a partir de las reglas en las que coinciden varias fuentes independientes y mide lo que cambian las skills.

La lectura la hicieron agentes de Claude, dirigidos por el responsable del proyecto, sin clonar ni ejecutar nada. Las [notas de lectura](../research/) están publicadas, y un veredicto equivocado es un fallo que puedes notificar.

## Contribuir

Las contribuciones son bienvenidas en inglés, y [CONTRIBUTING.md](../CONTRIBUTING.md) explica cómo hacerlas. Las correcciones a esta traducción son bienvenidas en español.

## Licencia y atribución

El contenido se publica con licencia [CC BY 4.0](../LICENSE) y el código con [Apache 2.0](../LICENSE-CODE). Ambas exigen atribución. Si copias, traduces o adaptas algo de este proyecto, muestra esta línea de atribución donde la vean tus lectores, en inglés y tal como está escrita:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Los repositorios del índice pertenecen a sus autores y conservan sus propias licencias.
