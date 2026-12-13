<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> O Claude, um modelo de IA, traduziu esta página a partir do [README em inglês](../README.md), e a tradução ainda não foi revista por nenhum falante nativo. A versão em inglês é a referência. Se lê português, pode [corrigir a tradução](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Rever pull requests](../examples/pr-review/) · [Experimentar a demonstração interativa](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproduzir o caso ou propor um exemplo](../examples/maintenance/#replay-a-business-rule)

Um índice com curadoria dos repositórios que ajudam a evitar conteúdo genérico de IA, um conjunto de skills curtas destiladas a partir deles e uma ferramenta de pontuação que indica se alguma coisa disto funciona.

Abrange a escrita, a documentação, o código, o design de interfaces, os kits de interface com que os agentes constroem, a publicação de uma aplicação, os gráficos, as apresentações, as imagens, o vídeo, o estilo de resposta dos agentes e as ferramentas que medem este conteúdo genérico ou protegem contra ele.

## O índice

Cada área tem a sua própria página, em inglês, com todas as entradas, o que cada uma faz e o nosso veredicto. Um veredicto pode ser crítico, e os projetos conhecidos constam da lista mesmo nesse caso.

- [Escrita](../index/writing.md)
- [Documentação](../index/docs.md)
- [Código](../index/code.md)
- [Design de interfaces](../index/design.md)
- [Kits de interface e sistemas de design](../index/ui-kits.md)
- [Publicação e lançamento](../index/shipping.md)
- [Gráficos e diagramas](../index/dataviz.md)
- [Apresentações](../index/slides.md)
- [Imagens](../index/images.md)
- [Vídeo e animação](../index/video.md)
- [Estilo de resposta dos agentes](../index/chat-style.md)
- [Medição](../index/measurement.md)
- [Defesas](../index/defences.md)

A [visão geral do índice](../index/README.md) explica como ler uma entrada e como as entradas são escolhidas.

## Usar as skills

As skills estão escritas em inglês. Um agente pode segui-las seja qual for a língua em que escreve.

| Skill | Use-a quando estiver |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | a escrever ou a editar textos que vão ser lidos por pessoas |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | a escrever, editar ou rever código |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | a escrever ou rever documentação para programadores |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | a conceber ou construir uma página web, um ecrã de aplicação ou um componente |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | a construir uma aplicação que vai chegar a utilizadores reais, ou a decidir se está pronta |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | a fazer ou rever um gráfico ou diagrama |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | a escrever ou montar uma apresentação |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | a responder num chat ou numa sessão de agente |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | a escrever um prompt para um modelo de geração de imagens, a desenhar uma imagem com código ou a rever uma imagem gerada |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | a fazer um vídeo ou um filme de animação, com código ou a partir de um prompt para um modelo de geração de vídeo |

Cada skill é um único ficheiro Markdown com menos de 800 palavras, com as fontes creditadas ao lado. As skills põem o processo antes da proibição: uma lista de padrões proibidos, por si só, levava o modelo para o hábito predefinido seguinte, por isso cada skill começa pelo que fazer e termina com salvaguardas contra a correção excessiva.

No Claude Code, instale-as todas como um plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Em qualquer outro agente, cole o corpo de um `SKILL.md` no ficheiro de regras que o seu agente lê e mantenha a linha de atribuição no fim.

Um agente vai obedecer ao texto de uma skill, por isso leia cada uma antes de a instalar, incluindo as nossas. As nossas não contêm comandos nem ligações para fora deste repositório.

## Pontuar o seu trabalho

```bash
python3 scorer/slop_score.py draft.md
```

A ferramenta de pontuação precisa do Python 3.9 ou mais recente e de nada mais. Conta apenas padrões superficiais: uma pontuação baixa não significa que o trabalho seja bom, e nenhuma pontuação diz quem escreveu um texto. Tem regras de redação para inglês, espanhol e outras 31 línguas. Os textos em qualquer outra língua passam só pelas verificações que valem em todas as línguas, como emojis usados como títulos. As regras para uma língua nova precisam de duas fontes escritas nessa língua, e pode ajudar com elas [nesta issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funciona?

Testámos cada skill no Claude Sonnet, com e sem ela, três vezes por prompt, e publicámos todas as respostas. Uma pontuação mais baixa mostra que o modelo seguiu a skill. Não mostra que os leitores prefiram o resultado, e ainda não se fez nenhuma comparação às cegas com pessoas. Ler as respostas ensinou mais do que as pontuações: sem a skill de escrita, o modelo inventava factos sempre que um prompt não os fornecia, e, com ela, deixava lacunas visíveis por preencher. A [página de avaliações](../evals/README.md), em inglês, apresenta os resultados e os seus limites.

## Porquê um índice e não uma grande fusão

Os conjuntos de regras longos são seguidos com menos rigor e custam mais. As fontes contradizem-se, boa parte é cópia e as licenças diferem. Por isso, o projeto remete para as fontes com um veredicto sobre cada uma, destila uma skill curta por área a partir das regras em que várias fontes independentes estão de acordo e mede o que as skills mudam.

Agentes do Claude fizeram a leitura, sob a orientação do responsável pelo projeto, e não clonaram nem executaram nada. As [notas de leitura](../research/) estão publicadas, e um veredicto errado é uma falha que pode assinalar.

## Contribuir

As contribuições são bem-vindas em inglês, e o [CONTRIBUTING.md](../CONTRIBUTING.md) explica como. As correções a esta tradução são bem-vindas em português.

## Licença e atribuição

O conteúdo está licenciado ao abrigo da [CC BY 4.0](../LICENSE) e o código ao abrigo da [Apache 2.0](../LICENSE-CODE). Ambas exigem atribuição. Se copiar, traduzir ou adaptar alguma coisa daqui, mostre esta linha de atribuição onde os seus leitores a possam ver, em inglês e tal como está escrita:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Os repositórios do índice pertencem aos seus autores e mantêm as suas próprias licenças.
