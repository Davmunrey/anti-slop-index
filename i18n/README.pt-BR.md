<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> O Claude, um modelo de IA, traduziu esta página a partir do [README em inglês](../README.md), e a tradução ainda não foi revisada por nenhum falante nativo. A versão em inglês é a referência. Se você lê português, pode [corrigir a tradução](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Revisar pull requests](../examples/pr-review/) · [Testar a demonstração interativa](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproduzir o caso ou enviar um exemplo](../examples/maintenance/#replay-a-business-rule)

Um índice com curadoria dos repositórios que ajudam a evitar conteúdo genérico de IA, um conjunto de skills curtas destiladas deles e uma ferramenta de pontuação que mostra se alguma coisa disso funciona.

Cobre escrita, documentação, código, design de interfaces, os kits de UI que os agentes usam para construir, a publicação de um aplicativo, gráficos, slides, imagens, vídeo, o estilo de resposta dos agentes e ferramentas que medem esse conteúdo genérico ou protegem contra ele.

## O índice

Cada área tem sua própria página, em inglês, com todas as entradas, o que cada uma faz e o nosso veredito. Um veredito pode ser crítico, e projetos conhecidos aparecem na lista mesmo nesse caso.

- [Escrita](../index/writing.md)
- [Documentação](../index/docs.md)
- [Código](../index/code.md)
- [Design de interfaces](../index/design.md)
- [Kits de UI e sistemas de design](../index/ui-kits.md)
- [Publicação e lançamento](../index/shipping.md)
- [Gráficos e diagramas](../index/dataviz.md)
- [Slides](../index/slides.md)
- [Imagens](../index/images.md)
- [Vídeo e animação](../index/video.md)
- [Estilo de resposta dos agentes](../index/chat-style.md)
- [Medição](../index/measurement.md)
- [Defesas](../index/defences.md)

A [visão geral do índice](../index/README.md) explica como ler uma entrada e como as entradas são escolhidas.

## Usar as skills

As skills estão escritas em inglês. Um agente pode segui-las seja qual for o idioma em que estiver escrevendo.

| Skill | Use quando estiver |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | escrevendo ou editando textos que pessoas vão ler |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | escrevendo, editando ou revisando código |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | escrevendo ou revisando documentação para desenvolvedores |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | projetando ou construindo uma página web, uma tela de aplicativo ou um componente |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | criando um aplicativo que vai chegar a usuários reais, ou decidindo se ele está pronto |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | fazendo ou revisando um gráfico ou diagrama |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | escrevendo ou montando uma apresentação de slides |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | respondendo em um chat ou em uma sessão de agente |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | escrevendo um prompt para um modelo de geração de imagens, desenhando uma imagem com código ou revisando uma imagem gerada |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | fazendo um vídeo ou um filme de animação, com código ou com um prompt para um modelo de geração de vídeo |

Cada skill é um único arquivo Markdown com menos de 800 palavras, com as fontes creditadas ao lado. As skills colocam o processo antes da proibição: uma lista de padrões proibidos, sozinha, levava o modelo ao próximo hábito automático, por isso cada skill começa pelo que fazer e termina com proteções contra a correção excessiva.

No Claude Code, instale todas como um plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Em qualquer outro agente, cole o corpo de um `SKILL.md` no arquivo de regras que o seu agente lê e mantenha a linha de atribuição no final.

Um agente vai obedecer ao texto de uma skill, então leia cada uma antes de instalar, inclusive as nossas. As nossas não contêm comandos nem links para fora deste repositório.

## Pontuar o seu trabalho

```bash
python3 scorer/slop_score.py draft.md
```

A ferramenta de pontuação precisa do Python 3.9 ou mais recente e de nada mais. Ela conta apenas padrões superficiais: uma pontuação baixa não significa que o trabalho seja bom, e nenhuma pontuação diz quem escreveu um texto. Tem regras de redação para inglês, espanhol e outros 31 idiomas. Textos em qualquer outro idioma passam só pelas verificações que valem para todos os idiomas, como emojis usados como títulos. Regras para um idioma novo precisam de duas fontes escritas nesse idioma, e você pode ajudar com elas [nesta issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funciona?

Testamos cada skill no Claude Sonnet, com e sem ela, três vezes por prompt, e publicamos todas as respostas. Uma pontuação mais baixa mostra que o modelo seguiu a skill. Não mostra que os leitores prefiram o resultado, e ainda não foi feita nenhuma comparação às cegas com pessoas. Ler as respostas ensinou mais do que as pontuações: sem a skill de escrita, o modelo inventava fatos sempre que um prompt não trazia nenhum, e, com ela, deixava lacunas visíveis para preencher. A [página de avaliações](../evals/README.md), em inglês, traz os resultados e seus limites.

## Por que um índice e não uma grande fusão

Conjuntos longos de regras são seguidos com menos rigor e custam mais. As fontes se contradizem, boa parte do material é cópia e as licenças são diferentes. Por isso o projeto traz links para as fontes com um veredito sobre cada uma, destila uma skill curta por área a partir das regras em que várias fontes independentes concordam e mede o que as skills mudam.

Agentes do Claude fizeram a leitura, sob a direção do mantenedor, e não clonaram nem executaram nada. As [notas de leitura](../research/) estão publicadas, e um veredito errado é um bug que você pode reportar.

## Contribuir

Contribuições são bem-vindas em inglês, e o [CONTRIBUTING.md](../CONTRIBUTING.md) explica como fazer. Correções a esta tradução são bem-vindas em português.

## Licença e atribuição

O conteúdo está licenciado sob [CC BY 4.0](../LICENSE) e o código sob [Apache 2.0](../LICENSE-CODE). As duas licenças exigem atribuição. Se você copiar, traduzir ou adaptar qualquer coisa daqui, mostre esta linha de atribuição onde seus leitores vão vê-la, em inglês e tal como está escrita:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Os repositórios do índice pertencem aos seus autores e mantêm as próprias licenças.
