<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, en AI-modell, har översatt den här sidan från [README-filen på engelska](../README.md), och ingen med svenska som modersmål har granskat den än. Det är den engelska versionen som gäller. Om du kan svenska kan du [rätta översättningen](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Granska pull requests](../examples/pr-review/) · [Prova den interaktiva demon](https://davmunrey.github.io/anti-slop-index/#playground) · [Kör exemplet igen eller lägg till ett eget](../examples/maintenance/#replay-a-business-rule)

Ett kurerat index över repon som hjälper dig att undvika generiskt AI-innehåll, en samling korta skills som destillerats ur dem och en poängräknare som visar om något av det fungerar.

Indexet täcker skrivande, dokumentation, kod, gränssnittsdesign, de UI-kit som agenter bygger med, lansering av appar, diagram, presentationer, bilder, video, agenters svarsstil, och verktyg som mäter AI-sörja eller skyddar mot den.

## Indexet

Varje område har en egen sida, på engelska, med alla poster, vad de gör och vårt omdöme om dem. Ett omdöme kan vara kritiskt, och välkända projekt tas med även då.

- [Skrivande](../index/writing.md)
- [Dokumentation](../index/docs.md)
- [Kod](../index/code.md)
- [Gränssnittsdesign](../index/design.md)
- [UI-kit och designsystem](../index/ui-kits.md)
- [Leverans och lansering](../index/shipping.md)
- [Diagram och figurer](../index/dataviz.md)
- [Presentationer](../index/slides.md)
- [Bilder](../index/images.md)
- [Video och animation](../index/video.md)
- [Agenters svarsstil](../index/chat-style.md)
- [Mätning](../index/measurement.md)
- [Försvar](../index/defences.md)

[Översikten över indexet](../index/README.md) förklarar hur du läser en post och hur posterna väljs ut.

## Använd skills

Alla skills är skrivna på engelska. En agent kan följa dem oavsett vilket språk den skriver på.

| Skill | Använd den när du |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | skriver eller redigerar text som människor ska läsa |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | skriver, redigerar eller granskar kod |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | skriver eller granskar dokumentation för utvecklare |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | utformar eller bygger en webbsida, en appvy eller en komponent |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | bygger en app som ska nå riktiga användare, eller avgör om den är redo |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | gör eller granskar ett diagram eller en figur |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | skriver eller bygger en presentation |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | svarar i en chatt eller en agentsession |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | skriver en prompt till en bildgenererande modell, ritar en bild med kod eller granskar en genererad bild |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | gör en video eller en animerad film, antingen med kod eller med en prompt till en videogenererande modell |

Varje skill är en enda Markdown-fil på under 800 ord, med källorna redovisade bredvid. De sätter arbetssätt före förbud: en lista med förbjudna mönster fick på egen hand bara modellen att gå vidare till sitt nästa standardval, så varje skill börjar med vad du ska göra och slutar med spärrar mot överkorrigering.

I Claude Code installerar du alla som ett plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

I alla andra agenter klistrar du in innehållet i en `SKILL.md` i den regelfil som din agent läser och låter källraden i slutet stå kvar.

En skill är text som en agent kommer att lyda, så läs varje skill innan du installerar den, våra inräknade. Våra innehåller inga kommandon och inga länkar utanför det här repot.

## Poängsätt ditt arbete

```bash
python3 scorer/slop_score.py draft.md
```

Poängräknaren kräver Python 3.9 eller senare och inget annat. Den räknar bara mönster på ytan: en låg poängsumma betyder inte att arbetet är bra, och ingen poängsumma säger vem som har skrivit en text. Den har regler för ordval och formuleringar på engelska, spanska och 31 andra språk. Text på andra språk får bara de kontroller som gäller på alla språk, till exempel emoji som rubriker. Regler för ett nytt språk kräver två källor skrivna på det språket, och du kan hjälpa till med dem i [det här ärendet](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Fungerar det?

Vi körde varje skill på Claude Sonnet, med och utan skillen, tre gånger per prompt, och publicerade alla svar. En lägre poängsumma visar att modellen följde skillen. Den visar inte att läsare föredrar resultatet, och någon blind jämförelse gjord av människor finns inte än. Att läsa svaren lärde oss mer än poängen: utan skillen för skrivande hittade modellen på fakta så fort en prompt inte gav några, och med den lämnade modellen synliga luckor att fylla i. [Sidan om utvärderingarna](../evals/README.md), på engelska, redovisar resultaten och deras begränsningar.

## Varför ett index och inte en stor sammanslagning

Långa regelverk följs mindre noga och kostar mer. Källorna motsäger varandra, mycket är kopior och licenserna skiljer sig åt. Därför länkar projektet till källorna med ett omdöme om var och en, destillerar en kort skill per område ur de regler som flera oberoende källor är överens om, och mäter vad varje skill förändrar.

Claude-agenter stod för läsningen, under ledning av den som underhåller projektet, och klonade och körde ingenting. [Läsanteckningarna](../research/) är publicerade, och ett felaktigt omdöme är en bugg som du kan rapportera.

## Bidra

Bidrag är välkomna på engelska, och [CONTRIBUTING.md](../CONTRIBUTING.md) förklarar hur. Rättelser till den här översättningen är välkomna på svenska.

## Licens och källhänvisning

Innehållet är licensierat under [CC BY 4.0](../LICENSE) och koden under [Apache 2.0](../LICENSE-CODE). Båda kräver att upphovet anges. Om du kopierar, översätter eller bearbetar något härifrån ska du visa den här raden där dina läsare ser den, på engelska och ordagrant:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repona i indexet tillhör sina upphovspersoner och behåller sina egna licenser.
