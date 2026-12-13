<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, en AI-model, har oversat denne side fra [README-filen på engelsk](../README.md), og ingen med dansk som modersmål har gennemgået den endnu. Den engelske version er den gældende. Hvis du kan dansk, kan du [rette oversættelsen](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Gennemgå pull requests](../examples/pr-review/) · [Prøv den interaktive demo](https://davmunrey.github.io/anti-slop-index/#playground) · [Kør eksemplet igen, eller tilføj dit eget](../examples/maintenance/#replay-a-business-rule)

Et kurateret indeks over de repositorier, der hjælper dig med at undgå generisk AI-indhold, et sæt korte skills destilleret fra dem og en pointtæller, der viser, om noget af det virker.

Indekset dækker skrivning, dokumentation, kode, brugerfladedesign, de UI-kits, som agenter bygger med, udgivelse af apps, grafer, slides, billeder, video, agenters svarstil samt værktøjer, der måler AI-bras eller beskytter mod det.

## Indekset

Hvert område har sin egen side, på engelsk, med alle opslag, hvad de gør, og vores vurdering af dem. En vurdering kan være kritisk, og kendte projekter kommer med, også når den er det.

- [Skrivning](../index/writing.md)
- [Dokumentation](../index/docs.md)
- [Kode](../index/code.md)
- [Brugerfladedesign](../index/design.md)
- [UI-kits og designsystemer](../index/ui-kits.md)
- [Udgivelse og lancering](../index/shipping.md)
- [Grafer og diagrammer](../index/dataviz.md)
- [Slides](../index/slides.md)
- [Billeder](../index/images.md)
- [Video og animation](../index/video.md)
- [Agenters svarstil](../index/chat-style.md)
- [Måling](../index/measurement.md)
- [Forsvar](../index/defences.md)

[Oversigten over indekset](../index/README.md) forklarer, hvordan du læser et opslag, og hvordan opslagene bliver udvalgt.

## Brug skills

Alle skills er skrevet på engelsk. En agent kan følge dem, uanset hvilket sprog den skriver på.

| Skill | Brug den, når du |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | skriver eller redigerer tekst, som mennesker skal læse |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | skriver, redigerer eller gennemgår kode |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | skriver eller gennemgår dokumentation til udviklere |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | designer eller bygger en webside, en app-skærm eller en komponent |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | bygger en app, der skal ud til rigtige brugere, eller vurderer, om den er klar |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | laver eller gennemgår en graf eller et diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | skriver eller bygger en præsentation |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | svarer i en chat eller en agentsession |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | skriver en prompt til en billedgenererende model, tegner et billede med kode eller gennemgår et genereret billede |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | laver en video eller en animationsfilm, enten med kode eller med en prompt til en videogenererende model |

Hver skill er én Markdown-fil på under 800 ord med kilderne angivet ved siden af. De sætter fremgangsmåde før forbud: En liste over forbudte mønstre fik i sig selv bare modellen til at gå videre til sin næste standardløsning, så hver skill begynder med, hvad du skal gøre, og slutter med værn mod overkorrektion.

I Claude Code installerer du dem alle som et plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

I alle andre agenter indsætter du indholdet af en `SKILL.md` i den regelfil, din agent læser, og beholder krediteringslinjen til sidst.

En skill er tekst, som en agent vil adlyde, så læs hver skill, før du installerer den, også vores. Vores indeholder ingen kommandoer og ingen links uden for dette repository.

## Giv dit arbejde point

```bash
python3 scorer/slop_score.py draft.md
```

Pointtælleren kræver Python 3.9 eller nyere og intet andet. Den tæller kun mønstre på overfladen: En lav pointsum betyder ikke, at arbejdet er godt, og ingen pointsum siger, hvem der har skrevet en tekst. Den har regler for ordvalg og formuleringer på engelsk, spansk og 31 andre sprog. Tekst på andre sprog får kun de kontroller, der gælder på alle sprog, fx emoji brugt som overskrifter. Regler for et nyt sprog kræver to kilder skrevet på det pågældende sprog, og du kan hjælpe med dem i [denne sag](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Virker det?

Vi kørte hver skill på Claude Sonnet, med og uden skillen, tre gange pr. prompt, og offentliggjorde alle svar. En lavere pointsum viser, at modellen fulgte skillen. Den viser ikke, at læserne foretrækker resultatet, og mennesker har endnu ikke foretaget nogen blind sammenligning. At læse svarene lærte os mere end pointsummerne: Uden skillen til skrivning opfandt modellen fakta, hver gang en prompt ikke gav nogen, og med den lod modellen synlige huller stå, som skulle udfyldes. [Siden om evalueringerne](../evals/README.md), på engelsk, gennemgår resultaterne og deres begrænsninger.

## Hvorfor et indeks og ikke én stor sammenlægning

Lange regelsæt bliver fulgt mindre nøje og koster mere. Kilderne modsiger hinanden, meget af det er kopier, og licenserne er forskellige. Derfor linker projektet til kilderne med en vurdering af hver enkelt, destillerer én kort skill pr. område ud fra de regler, som flere uafhængige kilder er enige om, og måler, hvad hver skill ændrer.

Claude-agenter stod for læsningen under ledelse af projektets vedligeholder og klonede og kørte intet. [Læsenoterne](../research/) er offentliggjort, og en forkert vurdering er en fejl, du kan indberette.

## Bidrag

Bidrag er velkomne på engelsk, og [CONTRIBUTING.md](../CONTRIBUTING.md) forklarer hvordan. Rettelser til denne oversættelse er velkomne på dansk.

## Licens og kreditering

Indholdet er licenseret under [CC BY 4.0](../LICENSE) og koden under [Apache 2.0](../LICENSE-CODE). Begge kræver kreditering. Hvis du kopierer, oversætter eller bearbejder noget herfra, skal du vise denne linje, hvor dine læsere kan se den, på engelsk og ordret:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repositorierne i indekset tilhører deres ophavspersoner og beholder deres egne licenser.
