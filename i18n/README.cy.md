<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Model deallusrwydd artiffisial a gyfieithodd y dudalen hon o’r [ffeil README Saesneg](../README.md). Nid oes siaradwr Cymraeg brodorol wedi ei gwirio eto. Y fersiwn Saesneg yw’r un i gyfeirio ati. Os ydych chi’n darllen Cymraeg, gallwch [gywiro’r cyfieithiad](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Adolygu ceisiadau tynnu](../examples/pr-review/) · [Rhowch gynnig ar y demo rhyngweithiol](https://davmunrey.github.io/anti-slop-index/#playground) · [Ailadroddwch yr enghraifft neu ychwanegwch un eich hun](../examples/maintenance/#replay-a-business-rule)

Yma fe gewch ddetholiad o ystorfeydd sy’n eich helpu i osgoi cynnwys ystrydebol wrth ddefnyddio deallusrwydd artiffisial. Rydyn ni wedi llunio canllawiau byr i asiantau (skills) ar sail yr ystorfeydd hyn. Mae teclyn yma hefyd sy’n rhoi sgôr i’ch gwaith er mwyn i chi weld a yw’r canllawiau’n gwneud gwahaniaeth.

Mae’r mynegai’n ymdrin ag ysgrifennu, dogfennaeth, cod, dylunio rhyngwynebau, y pecynnau mae asiantau’n eu defnyddio i greu rhyngwynebau, cyhoeddi apiau, siartiau, sleidiau, delweddau, fideo ac arddull atebion asiantau. Mae hefyd yn cynnwys offer i fesur faint o gynnwys ystrydebol sydd mewn darn o waith neu i’ch amddiffyn rhag cynnwys o’r fath.

## Y mynegai

Mae gan bob maes ei dudalen ei hun yn Saesneg. Cewch bob cofnod yno, ynghyd ag esboniad o’r hyn y mae’r prosiect yn ei wneud a’n barn ni amdano. Rydyn ni’n cynnwys prosiectau adnabyddus hyd yn oed pan fydd ein barn yn feirniadol.

- [Ysgrifennu](../index/writing.md)
- [Dogfennaeth](../index/docs.md)
- [Cod](../index/code.md)
- [Dylunio rhyngwynebau](../index/design.md)
- [Pecynnau rhyngwyneb defnyddiwr a systemau dylunio](../index/ui-kits.md)
- [Cyhoeddi a lansio](../index/shipping.md)
- [Siartiau a diagramau](../index/dataviz.md)
- [Sleidiau](../index/slides.md)
- [Delweddau](../index/images.md)
- [Fideo ac animeiddio](../index/video.md)
- [Arddull atebion asiantau](../index/chat-style.md)
- [Mesur](../index/measurement.md)
- [Amddiffyn](../index/defences.md)

Mae’r [trosolwg o’r mynegai](../index/README.md) yn esbonio sut i ddarllen cofnod a sut rydyn ni’n dewis beth i’w gynnwys.

## Defnyddio’r canllawiau

Mae’r canllawiau yn Saesneg. Gall asiant eu dilyn pa iaith bynnag y mae’n ysgrifennu ynddi.

| Canllaw | Pryd i ddefnyddio’r canllaw |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | ysgrifennu neu olygu testun y bydd pobl yn ei ddarllen |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | ysgrifennu, golygu neu adolygu cod |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | ysgrifennu neu adolygu dogfennaeth i ddatblygwyr |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | dylunio neu greu tudalen we, sgrin ap neu gydran |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | datblygu ap i ddefnyddwyr go iawn neu benderfynu a yw’n barod i’w gyhoeddi |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | creu neu adolygu siart neu ddiagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | ysgrifennu neu lunio cyflwyniad sleidiau |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | ateb mewn sgwrs neu mewn sesiwn gydag asiant |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | ysgrifennu cyfarwyddiadau i fodel sy’n cynhyrchu delweddau, tynnu llun â chod neu adolygu delwedd a gynhyrchwyd |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | creu fideo neu ffilm animeiddiedig â chod neu drwy roi cyfarwyddiadau i fodel sy’n cynhyrchu fideo |

Mae pob canllaw mewn un ffeil Markdown o lai nag 800 o eiriau. Mae’r ffynonellau wedi’u rhestru wrth ei ymyl. Pan roeson ni restr o batrymau i’w hosgoi i’r model heb unrhyw arweiniad arall, trodd at un arall o’i batrymau arferol. Dyna pam mae pob canllaw’n dechrau drwy ddweud beth i’w wneud ac yn gorffen â chyngor ar sut i osgoi gorgywiro.

Yn Claude Code, defnyddiwch y gorchymyn hwn i osod y canllawiau i gyd fel un ategyn.

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Os ydych chi’n defnyddio asiant arall, gludwch gorff ffeil `SKILL.md` yn y ffeil sy’n cynnwys rheolau’r asiant. Cadwch y llinell sy’n cydnabod yr awduron ar y diwedd.

Bydd yr asiant yn dilyn cyfarwyddiadau’r canllaw. Darllenwch bob canllaw cyn ei osod, gan gynnwys ein rhai ni. Does dim gorchmynion na dolenni at wefannau y tu allan i’r ystorfa hon yn ein canllawiau.

## Rhoi sgôr i’ch gwaith

```bash
python3 scorer/slop_score.py draft.md
```

Dim ond Python 3.9 neu fersiwn mwy diweddar sydd ei angen arnoch chi. Patrymau ar yr wyneb yn unig y mae’r teclyn yn eu cyfrif. Nid yw sgôr isel yn golygu bod y gwaith yn dda, ac ni all unrhyw sgôr ddweud pwy ysgrifennodd y testun. Mae rheolau geiriad ar gyfer Saesneg, Sbaeneg a 31 o ieithoedd eraill. Ar gyfer pob iaith arall, dim ond y profion sy’n berthnasol i bob iaith sy’n cael eu defnyddio, fel gwirio a oes emoji yn cael ei ddefnyddio fel pennawd. Mae angen dwy ffynhonnell wedi’u hysgrifennu yn yr iaith i ychwanegu rheolau ar gyfer iaith newydd. Gallwch helpu drwy [ddilyn y drafodaeth hon](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Ydy’r canllawiau’n gweithio?

Fe wnaethon ni brofi pob canllaw gyda Claude Sonnet. Ar gyfer pob cais, gwnaethon ni dri phrawf gyda’r canllaw a thri hebddo. Cyhoeddon ni bob ateb. Mae sgôr is yn dangos bod y model wedi dilyn y canllaw. Nid yw’n dweud a yw’n well gan ddarllenwyr y canlyniad. Does neb wedi cymharu’r atebion mewn prawf dall eto. Dysgon ni fwy drwy ddarllen yr atebion nag o’r sgoriau. Heb y canllaw ysgrifennu, roedd y model yn dyfeisio ffeithiau bob tro nad oedd y cais yn cynnwys rhai. Gyda’r canllaw, roedd yn gadael bylchau amlwg i’w llenwi. Mae’r [dudalen werthuso](../evals/README.md), yn Saesneg, yn rhoi’r canlyniadau ac yn egluro eu cyfyngiadau.

## Pam creu mynegai yn lle cyfuno popeth?

Mae rhestrau hir o reolau’n costio mwy i’w defnyddio ac nid yw modelau’n eu dilyn mor fanwl. Mae’r ffynonellau’n gwrth-ddweud ei gilydd, mae llawer ohonynt yn gopïau ac mae’r trwyddedau’n amrywio. Felly rydyn ni’n rhoi dolen i bob ffynhonnell ynghyd â’n barn amdani. Rydyn ni’n llunio un canllaw byr i bob maes o’r rheolau y mae sawl ffynhonnell annibynnol yn cytuno arnynt. Yna rydyn ni’n mesur beth sy’n newid wrth ddefnyddio’r canllawiau.

Asiantau Claude a ddarllenodd y deunydd dan gyfarwyddyd y sawl sy’n cynnal y prosiect. Wnaethon nhw ddim clonio na rhedeg unrhyw beth. Rydyn ni wedi cyhoeddi’r [nodiadau darllen](../research/). Os yw ein barn am brosiect yn anghywir, gallwch roi gwybod i ni am y gwall.

## Cyfrannu

Mae croeso i chi gyfrannu yn Saesneg. Mae [CONTRIBUTING.md](../CONTRIBUTING.md) yn esbonio sut. Gallwch anfon cywiriadau i’r cyfieithiad hwn yn Gymraeg.

## Trwyddedau a chydnabyddiaeth

Mae’r cynnwys o dan drwydded [CC BY 4.0](../LICENSE) a’r cod o dan drwydded [Apache 2.0](../LICENSE-CODE). Mae’r ddwy’n gofyn i chi gydnabod yr awduron. Os ydych chi’n copïo, cyfieithu neu addasu unrhyw beth yma, rhowch y llinell ganlynol lle gall eich darllenwyr ei gweld. Cadwch hi yn Saesneg, air am air.

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Mae’r ystorfeydd yn y mynegai’n perthyn i’w hawduron ac yn cadw eu trwyddedau eu hunain.
