<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, en KI-modell, har oversatt denne siden fra [README-filen på engelsk](../README.md), og ingen med norsk som morsmål har gått gjennom den ennå. Den engelske versjonen er den som gjelder. Hvis du kan norsk, kan du [rette oversettelsen](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Gå gjennom pull requests](../examples/pr-review/) · [Prøv den interaktive demoen](https://davmunrey.github.io/anti-slop-index/#playground) · [Gjenta eksemplet eller legg til ditt eget](../examples/maintenance/#replay-a-business-rule)

En kuratert indeks over repoer som hjelper deg å unngå generisk KI-innhold, et sett korte skills destillert fra dem og en poengteller som viser om noe av det virker.

Indeksen dekker skriving, dokumentasjon, kode, grensesnittdesign, UI-kitene som agenter bygger med, lansering av apper, diagrammer, lysbilder, bilder, video, svarstilen til agenter, og verktøy som måler KI-søppel eller verner mot det.

## Indeksen

Hvert område har sin egen side, på engelsk, med alle oppføringer, hva de gjør og vår vurdering av dem. En vurdering kan være kritisk, og kjente prosjekter tas med også da.

- [Skriving](../index/writing.md)
- [Dokumentasjon](../index/docs.md)
- [Kode](../index/code.md)
- [Grensesnittdesign](../index/design.md)
- [UI-kit og designsystemer](../index/ui-kits.md)
- [Leveranse og lansering](../index/shipping.md)
- [Diagrammer og figurer](../index/dataviz.md)
- [Lysbilder](../index/slides.md)
- [Bilder](../index/images.md)
- [Video og animasjon](../index/video.md)
- [Svarstilen til agenter](../index/chat-style.md)
- [Måling](../index/measurement.md)
- [Forsvar](../index/defences.md)

[Oversikten over indeksen](../index/README.md) forklarer hvordan du leser en oppføring, og hvordan oppføringene blir valgt ut.

## Bruk av skills

Alle skills er skrevet på engelsk. En agent kan følge dem uansett hvilket språk den skriver på.

| Skill | Bruk den når du |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | skriver eller redigerer tekst som folk skal lese |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | skriver, redigerer eller går gjennom kode |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | skriver eller går gjennom dokumentasjon for utviklere |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | designer eller bygger en nettside, en appskjerm eller en komponent |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | bygger en app som skal ut til ekte brukere, eller vurderer om den er klar |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | lager eller vurderer et diagram eller en figur |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | skriver eller bygger en lysbildepresentasjon |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | svarer i en chat eller en agentøkt |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | skriver en prompt til en bildegenererende modell, tegner et bilde med kode eller vurderer et generert bilde |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | lager en video eller en animasjonsfilm, enten med kode eller med en prompt til en videogenererende modell |

Hver skill er én Markdown-fil på under 800 ord, med kildene oppgitt ved siden av. De setter framgangsmåte foran forbud: en liste over forbudte mønstre fikk på egen hånd bare modellen til å gå over til neste standardvalg, så hver skill begynner med hva du skal gjøre, og slutter med sperrer mot overkorrigering.

I Claude Code installerer du alle sammen som en plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

I alle andre agenter limer du inn innholdet i en `SKILL.md` i regelfilen som agenten din leser, og lar kildehenvisningen på slutten stå.

En skill er tekst som en agent kommer til å adlyde, så les hver skill før du installerer den, også våre. Våre inneholder ingen kommandoer og ingen lenker utenfor dette repoet.

## Gi arbeidet ditt en poengsum

```bash
python3 scorer/slop_score.py draft.md
```

Poengtelleren trenger Python 3.9 eller nyere og ingenting annet. Den teller bare mønstre på overflaten: en lav poengsum betyr ikke at arbeidet er godt, og ingen poengsum sier hvem som har skrevet en tekst. Den har regler for ordvalg og formuleringer på engelsk, spansk og 31 andre språk. Tekst på andre språk får bare de kontrollene som gjelder på alle språk, for eksempel emoji brukt som overskrifter. Regler for et nytt språk krever to kilder skrevet på det språket, og du kan hjelpe til med dem i [denne saken](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Virker det?

Vi kjørte hver skill på Claude Sonnet, med og uten skillen, tre ganger per prompt, og publiserte alle svarene. En lavere poengsum viser at modellen fulgte skillen. Den viser ikke at leserne foretrekker resultatet, og ingen blind sammenligning gjort av mennesker er gjennomført ennå. Å lese svarene lærte oss mer enn poengsummene: uten skillen for skriving fant modellen på fakta hver gang en prompt ikke ga noen, og med den lot modellen synlige hull stå igjen som må fylles ut. [Siden om evalueringene](../evals/README.md), på engelsk, viser resultatene og begrensningene deres.

## Hvorfor en indeks og ikke én stor sammenslåing

Lange regelsett blir fulgt mindre nøye og koster mer. Kildene motsier hverandre, mye av innholdet er kopier, og lisensene er ulike. Derfor lenker prosjektet til kildene med en vurdering av hver enkelt, destillerer én kort skill per område fra reglene som flere uavhengige kilder er enige om, og måler hva hver skill endrer.

Claude-agenter sto for lesingen, styrt av vedlikeholderen, og klonet og kjørte ingenting. [Lesenotatene](../research/) er publisert, og en feilaktig vurdering er en bug du kan melde inn.

## Bidra

Bidrag er velkomne på engelsk, og [CONTRIBUTING.md](../CONTRIBUTING.md) forklarer hvordan. Rettelser til denne oversettelsen tas gjerne imot på norsk.

## Lisens og kreditering

Innholdet er lisensiert under [CC BY 4.0](../LICENSE) og koden under [Apache 2.0](../LICENSE-CODE). Begge krever kreditering. Hvis du kopierer, oversetter eller bearbeider noe herfra, skal du vise denne linjen der leserne dine ser den, på engelsk og nøyaktig slik den står:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repoene i indeksen tilhører opphavspersonene sine og beholder sine egne lisenser.
