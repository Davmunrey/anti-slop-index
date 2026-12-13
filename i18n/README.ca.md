<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, un model d'IA, ha traduït aquesta pàgina a partir del [README en anglès](../README.md), i encara no l'ha revisada cap parlant nadiu. La versió en anglès és la de referència. Si sabeu català, podeu [corregir la traducció](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Revisió de pull requests](../examples/pr-review/) · [Proveu la demostració interactiva](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproduïu el cas o aporteu-ne un](../examples/maintenance/#replay-a-business-rule)

Un índex seleccionat dels repositoris que ajuden a evitar el contingut genèric generat per IA, un conjunt de skills breus destil·lades a partir d'aquests repositoris i una eina de puntuació que indica si res de tot això funciona.

Cobreix la redacció, la documentació, el codi, el disseny d'interfícies, els kits d'interfície amb què construeixen els agents, la publicació d'una aplicació, els gràfics, les presentacions, les imatges, el vídeo, l'estil de resposta dels agents i les eines que mesuren aquest contingut genèric o en protegeixen.

## L'índex

Cada àrea té una pàgina pròpia, en anglès, amb totes les entrades, què fa cadascuna i el nostre veredicte. Un veredicte pot ser crític, i els projectes coneguts hi apareixen encara que ho sigui.

- [Redacció](../index/writing.md)
- [Documentació](../index/docs.md)
- [Codi](../index/code.md)
- [Disseny d'interfícies](../index/design.md)
- [Kits d'interfície i sistemes de disseny](../index/ui-kits.md)
- [Publicació i llançament](../index/shipping.md)
- [Gràfics i diagrames](../index/dataviz.md)
- [Presentacions](../index/slides.md)
- [Imatges](../index/images.md)
- [Vídeo i animació](../index/video.md)
- [Estil de resposta dels agents](../index/chat-style.md)
- [Mesura](../index/measurement.md)
- [Defenses](../index/defences.md)

La [visió general de l'índex](../index/README.md) explica com es llegeix una entrada i com es trien.

## Utilitzar les skills

Les skills estan escrites en anglès. Un agent les pot seguir sigui quina sigui la llengua en què escriu.

| Skill | Feu-la servir quan |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | escriviu o editeu textos que llegiran persones |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | escriviu, editeu o reviseu codi |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | escriviu o reviseu documentació per a desenvolupadors |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | dissenyeu o construïu una pàgina web, una pantalla d'aplicació o un component |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | creeu una aplicació que arribarà a usuaris reals, o decidiu si està a punt |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | feu o reviseu un gràfic o un diagrama |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | escriviu o munteu una presentació |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | responeu en un xat o en una sessió d'agent |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | escriviu una instrucció per a un model de generació d'imatges, feu un dibuix amb codi o reviseu una imatge generada |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | feu un vídeo o una pel·lícula d'animació, amb codi o amb una instrucció per a un model de generació de vídeo |

Cada skill és un únic fitxer Markdown de menys de 800 paraules, amb les fonts citades al costat. Les skills posen el procés abans de la prohibició: una llista de patrons prohibits, tota sola, empenyia el model cap a la següent opció per defecte, i per això cada skill comença pel que cal fer i acaba amb salvaguardes contra la correcció excessiva.

A Claude Code, instal·leu-les totes com a connector:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

En qualsevol altre agent, enganxeu el cos d'un `SKILL.md` al fitxer de regles que llegeix el vostre agent i conserveu la línia d'atribució del final.

Un agent obeirà el text d'una skill, així que llegiu cada skill abans d'instal·lar-la, també les nostres. Les nostres no contenen ordres ni enllaços fora d'aquest repositori.

## Puntuar la vostra feina

```bash
python3 scorer/slop_score.py draft.md
```

L'eina de puntuació necessita Python 3.9 o posterior, i res més. Només compta patrons superficials: una puntuació baixa no vol dir que la feina sigui bona, i cap puntuació no diu qui ha escrit un text. Té regles de redacció per a l'anglès, el castellà i 31 llengües més. Els textos en qualsevol altra llengua passen únicament les comprovacions que valen per a totes les llengües, com ara els emojis fets servir com a títols. Les regles per a una llengua nova necessiten dues fonts escrites en aquesta llengua, i hi podeu ajudar en [aquesta incidència](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funciona?

Hem provat cada skill a Claude Sonnet, amb la skill i sense, tres vegades per instrucció, i hem publicat totes les respostes. Una puntuació més baixa mostra que el model ha seguit la skill. No mostra que els lectors prefereixin el resultat, i encara no s'ha fet cap comparació a cegues amb persones. Llegir les respostes ha ensenyat més que les puntuacions: sense la skill de redacció, el model s'inventava fets cada vegada que una instrucció no en donava, i amb la skill deixava buits visibles per omplir. La [pàgina d'avaluacions](../evals/README.md), en anglès, recull els resultats i els seus límits.

## Per què un índex i no una gran fusió

Els conjunts de regles llargs es segueixen amb menys rigor i costen més. Les fonts es contradiuen entre si, bona part són còpies i les llicències són diferents. Per això el projecte enllaça les fonts amb un veredicte sobre cadascuna, destil·la una skill breu per àrea a partir de les regles en què coincideixen diverses fonts independents i mesura què canvien les skills.

La lectura la van fer agents de Claude, dirigits pel mantenidor, que no van clonar ni executar res. Les [notes de lectura](../research/) estan publicades, i un veredicte equivocat és un error que podeu notificar.

## Contribuir

Les contribucions són benvingudes en anglès, i [CONTRIBUTING.md](../CONTRIBUTING.md) explica com fer-les. Les correccions d'aquesta traducció són benvingudes en català.

## Llicència i atribució

El contingut es distribueix amb la llicència [CC BY 4.0](../LICENSE) i el codi, amb [Apache 2.0](../LICENSE-CODE). Totes dues exigeixen atribució. Si copieu, traduïu o adapteu qualsevol cosa d'aquest projecte, mostreu aquesta línia d'atribució on la puguin veure els vostres lectors, en anglès i tal com està escrita:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Els repositoris de l'índex pertanyen als seus autors i conserven les seves pròpies llicències.
