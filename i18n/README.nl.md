<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, een AI-model, heeft deze pagina vertaald uit de [Engelse README](../README.md), en nog geen moedertaalspreker heeft de vertaling nagekeken. De Engelse versie is leidend. Lees je Nederlands, dan kun je [de vertaling verbeteren](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Pull requests beoordelen](../examples/pr-review/) · [De interactieve demo proberen](https://davmunrey.github.io/anti-slop-index/#playground) · [Het voorbeeld herhalen of zelf een voorbeeld toevoegen](../examples/maintenance/#replay-a-business-rule)

Een zorgvuldig samengestelde index van repository's die je helpen generieke AI-output te vermijden, een reeks korte skills die daaruit zijn gedistilleerd, en een scoringsscript dat laat zien of er iets van werkt.

De index bestrijkt schrijven, documentatie, code, interfaceontwerp, de UI-kits waarmee agents bouwen, het uitbrengen van een app, grafieken, slides, afbeeldingen, video, de antwoordstijl van agents, en tools die AI-prut meten of ertegen beschermen.

## De index

Elk gebied heeft een eigen pagina in het Engels, met alle vermeldingen, wat ze doen en ons oordeel erover. Een oordeel kan kritisch zijn, en bekende projecten worden ook dan opgenomen.

- [Schrijven](../index/writing.md)
- [Documentatie](../index/docs.md)
- [Code](../index/code.md)
- [Interfaceontwerp](../index/design.md)
- [UI-kits en designsystemen](../index/ui-kits.md)
- [Uitbrengen en lanceren](../index/shipping.md)
- [Grafieken en diagrammen](../index/dataviz.md)
- [Slides](../index/slides.md)
- [Afbeeldingen](../index/images.md)
- [Video en animatie](../index/video.md)
- [Antwoordstijl van agents](../index/chat-style.md)
- [Meten](../index/measurement.md)
- [Verdediging](../index/defences.md)

Het [overzicht van de index](../index/README.md) legt uit hoe je een vermelding leest en hoe vermeldingen worden gekozen.

## De skills gebruiken

De skills zijn in het Engels geschreven. Een agent kan ze volgen, in welke taal hij ook schrijft.

| Skill | Gebruik hem als je |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | tekst schrijft of redigeert die mensen gaan lezen |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | code schrijft, redigeert of reviewt |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | documentatie voor ontwikkelaars schrijft of beoordeelt |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | een webpagina, app-scherm of component ontwerpt of bouwt |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | een app bouwt die echte gebruikers gaat bereiken, of beslist of die klaar is |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | een grafiek of diagram maakt of beoordeelt |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | een presentatie schrijft of opbouwt |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | antwoordt in een chat of agentsessie |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | een prompt schrijft voor een model dat afbeeldingen maakt, met code een afbeelding tekent of een gegenereerde afbeelding beoordeelt |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | een video of animatiefilm maakt, met code of met een prompt voor een model dat video maakt |

Elke skill is één Markdown-bestand van minder dan 800 woorden, met de bronnen ernaast vermeld. De skills zetten werkwijze vóór verbod: een lijst met verboden patronen alleen dreef het model naar zijn volgende vaste gewoonte, dus elke skill begint met wat je moet doen en eindigt met waarborgen tegen overcorrectie.

In Claude Code installeer je ze allemaal als plug-in:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

In elke andere agent plak je de inhoud van een `SKILL.md` in het regelbestand dat je agent leest, en laat je de bronvermelding aan het eind staan.

Een skill is tekst die een agent zal opvolgen, dus lees een skill voordat je hem installeert, ook de onze. De onze bevatten geen commando's en geen links buiten deze repository.

## Je werk scoren

```bash
python3 scorer/slop_score.py draft.md
```

Het scoringsscript heeft Python 3.9 of nieuwer nodig en verder niets. Het telt alleen patronen aan de oppervlakte: een lage score betekent niet dat het werk goed is, en geen enkele score zegt wie een tekst heeft geschreven. Het heeft formuleringsregels voor het Engels, het Spaans en 31 andere talen. Tekst in een andere taal krijgt alleen de controles die in elke taal opgaan, zoals emoji als kopjes. Regels voor een nieuwe taal vereisen twee bronnen die in die taal zijn geschreven, en je kunt daarbij helpen in [dit issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Werkt het?

We hebben elke skill op Claude Sonnet getest, met en zonder de skill, drie keer per prompt, en elk antwoord gepubliceerd. Een lagere score laat zien dat het model de skill volgde. Die laat niet zien dat lezers het resultaat beter vinden, en een blinde vergelijking door mensen is nog niet gedaan. De antwoorden lezen leerde ons meer dan de scores: zonder de schrijfskill verzon het model feiten zodra een prompt er geen gaf, en met de skill liet het zichtbare gaten open om in te vullen. De [evaluatiepagina](../evals/README.md), in het Engels, geeft de resultaten en hun beperkingen.

## Waarom een index en niet één grote samenvoeging

Lange regelsets worden minder nauwkeurig gevolgd en kosten meer. De bronnen spreken elkaar tegen, veel ervan is gekopieerd en de licenties verschillen. Daarom linkt het project naar de bronnen met een oordeel over elk ervan, distilleert het per gebied één korte skill uit de regels waarover meerdere onafhankelijke bronnen het eens zijn, en meet het wat de skills veranderen.

Claude-agents deden het leeswerk, onder leiding van de beheerder, en hebben niets gekloond of uitgevoerd. De [leesnotities](../research/) zijn openbaar, en een verkeerd oordeel is een bug die je kunt melden.

## Bijdragen

Bijdragen zijn welkom in het Engels, en [CONTRIBUTING.md](../CONTRIBUTING.md) legt uit hoe dat werkt. Correcties op deze vertaling zijn welkom in het Nederlands.

## Licentie en naamsvermelding

Inhoud valt onder [CC BY 4.0](../LICENSE) en code onder [Apache 2.0](../LICENSE-CODE). Beide vereisen naamsvermelding. Kopieer, vertaal of bewerk je iets van hier, toon dan deze regel waar je lezers hem zien, in het Engels en letterlijk zoals hij er staat:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

De repository's in de index zijn van hun makers en houden hun eigen licenties.
