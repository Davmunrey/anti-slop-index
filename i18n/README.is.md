<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Gervigreindarlíkan þýddi þessa síðu úr [ensku README-skránni](../README.md). Enginn með íslensku að móðurmáli hefur enn farið yfir þýðinguna. Enska útgáfan er til viðmiðunar. Ef þú lest íslensku geturðu [leiðrétt þýðinguna](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Yfirfara breytingabeiðnir](../examples/pr-review/) · [Prófaðu gagnvirka sýnidæmið](https://davmunrey.github.io/anti-slop-index/#playground) · [Endurtaktu dæmið eða bættu við þínu eigin](../examples/maintenance/#replay-a-business-rule)

Hér er úrval af kóðasöfnum sem hjálpa þér að forðast að allt sem þú býrð til með gervigreind verði einsleitt. Við höfum tekið saman stuttar leiðbeiningar (e. skills) fyrir gervigreindarfulltrúa upp úr þessum söfnum. Hér er líka tól sem gefur verkinu þínu einkunn svo þú getir séð hvort leiðbeiningarnar skila árangri.

Skráin nær yfir ritun, skjölun, kóða, hönnun notendaviðmóta, íhlutasöfn sem fulltrúarnir nota til að smíða viðmót, útgáfu forrita, gröf, glærur, myndir, myndbönd og stílinn í svörum fulltrúanna. Þar eru líka tól til að mæla hversu einsleitt efnið er eða verjast slíku efni.

## Skráin

Hver flokkur hefur sína eigin síðu á ensku. Þar er öllum verkefnum í flokknum lýst og við segjum álit okkar á hverju þeirra. Þekkt verkefni fá að vera með þótt við séum gagnrýnin á þau.

- [Ritun](../index/writing.md)
- [Skjölun](../index/docs.md)
- [Kóði](../index/code.md)
- [Hönnun notendaviðmóta](../index/design.md)
- [Íhlutasöfn fyrir notendaviðmót og hönnunarkerfi](../index/ui-kits.md)
- [Útgáfa og kynning](../index/shipping.md)
- [Gröf og skýringarmyndir](../index/dataviz.md)
- [Glærur](../index/slides.md)
- [Myndir](../index/images.md)
- [Myndbönd og hreyfimyndir](../index/video.md)
- [Stíll í svörum gervigreindarfulltrúa](../index/chat-style.md)
- [Mælingar](../index/measurement.md)
- [Varnir](../index/defences.md)

Í [yfirliti yfir skrána](../index/README.md) útskýrum við hvernig á að lesa hverja færslu og hvernig við veljum verkefnin.

## Hvernig á að nota leiðbeiningarnar

Leiðbeiningarnar eru á ensku. Gervigreindarfulltrúi getur fylgt þeim óháð því á hvaða tungumáli hann skrifar.

| Leiðbeiningar | Notaðu þær þegar þú |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | skrifar eða ritstýrir texta sem fólk á að lesa |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | skrifar kóða, breytir honum eða ferð yfir hann |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | skrifar eða ferð yfir leiðbeiningar fyrir forritara |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | hannar eða smíðar vefsíðu, skjámynd í forriti eða íhlut |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | þróar forrit sem fólk mun nota eða metur hvort það sé tilbúið til útgáfu |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | býrð til eða ferð yfir graf eða skýringarmynd |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | skrifar texta á glærur eða setur saman glærukynningu |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | svarar í spjalli eða í vinnulotu með gervigreindarfulltrúa |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | skrifar fyrirmæli handa myndlíkani, teiknar með kóða eða ferð yfir mynd sem líkan hefur búið til |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | býrð til myndband eða hreyfimynd með kóða eða með því að gefa myndbandslíkani fyrirmæli |

Leiðbeiningarnar fyrir hvern flokk eru í einni Markdown-skrá með innan við 800 orðum. Heimildir fylgja með. Þegar við gáfum líkaninu eingöngu lista yfir mynstur sem það ætti að forðast valdi það einfaldlega annað kunnuglegt mynstur. Þess vegna byrja allar leiðbeiningarnar á því hvað eigi að gera og enda á ráðum um hvernig megi forðast óþarfar leiðréttingar.

Í Claude Code geturðu sett allar leiðbeiningarnar upp sem eina viðbót með þessari skipun.

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Ef þú notar annan fulltrúa skaltu líma meginmál `SKILL.md` í regluskrána sem fulltrúinn les. Haltu línunni með upplýsingum um höfunda í lokin.

Fulltrúinn fylgir fyrirmælunum í leiðbeiningunum. Lestu þær áður en þú setur þær upp, líka okkar leiðbeiningar. Í þeim eru hvorki skipanir sem hægt er að keyra né tenglar út fyrir þetta kóðasafn.

## Fáðu einkunn fyrir verkið þitt

```bash
python3 scorer/slop_score.py draft.md
```

Þú þarft aðeins Python 3.9 eða nýrri útgáfu. Tólið telur bara mynstur á yfirborðinu. Lág einkunn segir ekkert um hvort verkið sé gott og engin einkunn segir hver skrifaði textann. Tólið hefur reglur um orðalag fyrir ensku, spænsku og 31 annað tungumál. Á öðrum tungumálum athugar það aðeins atriði sem eiga við um öll mál, svo sem hvort tjákn séu notuð sem fyrirsagnir. Til að bæta við reglum fyrir nýtt tungumál þarf tvær heimildir sem skrifaðar eru á því máli. Þú getur lagt þitt af mörkum í [þessari umræðu](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Skila leiðbeiningarnar árangri?

Við prófuðum allar leiðbeiningarnar með Claude Sonnet. Við lögðum hverja beiðni fyrir líkanið þrisvar með leiðbeiningunum og þrisvar án þeirra og birtum öll svörin. Lægri einkunn sýnir að líkanið fylgdi leiðbeiningunum. Hún segir ekkert um hvort lesendum líki útkoman betur. Við höfum enn ekki látið fólk bera svörin saman í blindprófi. Við lærðum meira af því að lesa svörin en að skoða einkunnirnar. Án leiðbeininga um ritun skáldaði líkanið upp staðreyndir í hvert sinn sem þær vantaði í beiðnina. Með leiðbeiningunum skildi það eftir auða reiti sem auðvelt var að sjá og fylla út. Á [síðunni um matið](../evals/README.md) er fjallað um niðurstöðurnar og takmarkanir þeirra á ensku.

## Af hverju höldum við skrá í stað þess að sameina allt?

Það kostar meira að nota langa reglulista og líkön fylgja þeim síður í þaula. Heimildum ber ekki saman, margar eru afrit hver af annarri og notkunarleyfin eru ólík. Þess vegna birtum við tengil á hverja heimild ásamt mati okkar á henni. Við tökum saman stuttar leiðbeiningar fyrir hvern flokk út frá reglum sem nokkrar óháðar heimildir eru sammála um. Síðan mælum við hvaða áhrif leiðbeiningarnar hafa.

Gervigreindarfulltrúar Claude lásu efnið undir stjórn umsjónarmanns verkefnisins. Þeir hvorki klónuðu né keyrðu neitt. Við höfum birt [glósurnar frá lestrinum](../research/). Ef mat okkar er rangt geturðu tilkynnt villuna.

## Svona geturðu tekið þátt

Við tökum fagnandi við framlögum á ensku. Í [CONTRIBUTING.md](../CONTRIBUTING.md) er útskýrt hvernig þú getur tekið þátt. Þú getur sent leiðréttingar á þessari þýðingu á íslensku.

## Notkunarleyfi og tilvísun til höfunda

Efnið er gefið út með leyfinu [CC BY 4.0](../LICENSE) og kóðinn með [Apache 2.0](../LICENSE-CODE). Bæði leyfin krefjast þess að höfunda sé getið. Ef þú afritar, þýðir eða aðlagar eitthvað héðan skaltu birta eftirfarandi línu þar sem lesendur sjá hana. Hafðu hana á ensku, nákvæmlega eins og hún er hér.

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Kóðasöfnin í skránni eru í eigu höfunda þeirra og halda eigin notkunarleyfum.
