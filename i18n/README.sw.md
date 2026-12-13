<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, modeli ya akili bandia, ilitafsiri ukurasa huu kutoka kwenye [README ya Kiingereza](../README.md), na bado hakuna mzungumzaji wa Kiswahili kama lugha ya kwanza aliyeukagua. Toleo la Kiingereza ndilo rejea. Ukisoma Kiswahili, unaweza [kusahihisha tafsiri](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Kagua maombi ya kuunganisha msimbo](../examples/pr-review/) · [Jaribu onyesho shirikishi](https://davmunrey.github.io/anti-slop-index/#playground) · [Rudia mfano au ongeza wako](../examples/maintenance/#replay-a-business-rule)

Faharasa teule ya hazina zinazokusaidia kuepuka matokeo ya kimazoea ya akili bandia, seti ya stadi fupi zilizotokana nazo, na zana ya kutoa alama inayokuonyesha kama chochote kati ya hivi kinafanya kazi.

Inashughulikia uandishi, nyaraka, msimbo, usanifu wa kiolesura, vifurushi vya kiolesura ambavyo mawakala hujengea, kuzindua programu, chati, slaidi, picha, video, mtindo wa majibu ya mawakala, na zana zinazopima maudhui duni ya akili bandia yanayozalishwa kwa wingi au zinazoyazuia.

## Faharasa

Kila eneo lina ukurasa wake, kwa Kiingereza, wenye kila ingizo, kazi yake na tathmini yetu juu yake. Tathmini inaweza kuwa ya kukosoa, na miradi inayojulikana sana huorodheshwa hata ikipata tathmini ya aina hiyo.

- [Uandishi](../index/writing.md)
- [Nyaraka](../index/docs.md)
- [Msimbo](../index/code.md)
- [Usanifu wa kiolesura](../index/design.md)
- [Vifurushi vya kiolesura na mifumo ya usanifu](../index/ui-kits.md)
- [Utoaji na uzinduzi](../index/shipping.md)
- [Chati na michoro](../index/dataviz.md)
- [Slaidi](../index/slides.md)
- [Picha](../index/images.md)
- [Video na uhuishaji](../index/video.md)
- [Mtindo wa majibu ya mawakala](../index/chat-style.md)
- [Upimaji](../index/measurement.md)
- [Kinga](../index/defences.md)

[Muhtasari wa faharasa](../index/README.md) unaeleza jinsi ya kusoma ingizo na jinsi maingizo yanavyochaguliwa.

## Tumia stadi

Stadi zimeandikwa kwa Kiingereza. Wakala anaweza kuzifuata huku akiandika kwa lugha yoyote.

| Stadi | Itumie wakati |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | unaandika au unahariri maandishi yatakayosomwa na watu |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | unaandika, unahariri au unakagua msimbo |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | unaandika au kukagua nyaraka za wasanidi programu |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | unasanifu au unajenga ukurasa wa wavuti, skrini ya programu au kijenzi |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | unajenga programu ambayo watumiaji halisi wataifikia, au unaamua kama iko tayari |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | unatengeneza au unakagua chati au mchoro |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | unaandika au unaandaa wasilisho la slaidi |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | unajibu kwenye gumzo au kikao cha wakala |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | unaandika kidokezo kwa modeli inayotengeneza picha, unachora picha kwa msimbo au unakagua picha iliyotengenezwa na modeli |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | unatengeneza video au filamu ya uhuishaji, iwe kwa msimbo au kwa kuipa kidokezo modeli inayotengeneza video |

Kila stadi ni faili moja ya Markdown yenye maneno chini ya 800, na vyanzo vyake vimetajwa kando yake. Stadi hutanguliza mchakato mbele ya makatazo: orodha ya mitindo iliyokatazwa peke yake ilisukuma modeli kwenye chaguo-msingi lake linalofuata, kwa hiyo kila stadi huanza na kile cha kufanya na kumalizia kwa tahadhari dhidi ya kusahihisha kupita kiasi.

Katika Claude Code, zisakinishe zote kama programu-jalizi:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Kwa wakala mwingine yeyote, bandika kiini cha `SKILL.md` kwenye faili ya kanuni ambayo wakala wako husoma, na uhifadhi mstari wa kutaja chanzo ulio mwishoni.

Stadi ni maandishi ambayo wakala atayatii, kwa hiyo soma stadi yoyote kabla ya kuisakinisha, zikiwemo zetu. Stadi zetu hazina amri zozote wala viungo vinavyoelekeza nje ya hazina hii.

## Ipe kazi yako alama

```bash
python3 scorer/slop_score.py draft.md
```

Zana ya kutoa alama haihitaji kitu kingine isipokuwa Python 3.9 au toleo jipya zaidi. Inahesabu mitindo ya juu juu pekee: alama ya chini haimaanishi kwamba kazi ni nzuri, na hakuna alama inayoonyesha nani aliandika maandishi. Ina kanuni za uchaguzi na mpangilio wa maneno kwa Kiingereza, Kihispania na lugha nyingine 31. Maandishi ya lugha nyingine yoyote hupitia tu ukaguzi unaofaa katika kila lugha, kama vile emoji zinazotumika kama vichwa. Kanuni za lugha mpya zinahitaji vyanzo viwili vilivyoandikwa kwa lugha hiyo, na unaweza kusaidia kuziandaa katika [suala hili](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Je, inafanya kazi

Tuliendesha vidokezo kwenye Claude Sonnet kwa kila stadi na bila stadi hiyo, mara tatu kwa kila kidokezo, na tukachapisha majibu yote. Alama ya chini zaidi inaonyesha kwamba modeli ilifuata stadi. Haionyeshi kwamba wasomaji wanapendelea matokeo, na bado hakuna ulinganisho uliofanywa na watu wasiojua jibu lipi limetoka wapi. Kusoma majibu kulitufundisha zaidi kuliko alama: bila stadi ya uandishi, modeli ilibuni taarifa kila kidokezo kilipokosa taarifa, na ikiwa na stadi hiyo, iliacha mapengo yanayoonekana ya kujazwa. [Ukurasa wa majaribio](../evals/README.md), kwa Kiingereza, unaeleza matokeo na mipaka yake.

## Kwa nini faharasa na si muunganiko mmoja mkubwa

Seti ndefu za kanuni hufuatwa kwa umakini mdogo na hugharimu zaidi. Vyanzo vinapingana, sehemu kubwa yao ni nakala, na leseni zao zinatofautiana. Kwa hiyo mradi unaweka viungo vya vyanzo pamoja na tathmini ya kila kimoja, unachuja stadi moja fupi kwa kila eneo kutoka kwenye kanuni ambazo vyanzo kadhaa huru vinakubaliana nazo, na unapima kile ambacho stadi zinabadilisha.

Mawakala wa Claude ndio waliosoma, kwa maelekezo ya msimamizi wa mradi, na hawakunakili wala kuendesha chochote. [Maelezo ya usomaji](../research/) yamechapishwa, na tathmini isiyo sahihi ni hitilafu unayoweza kuiripoti.

## Changia

Michango inakaribishwa kwa Kiingereza, na [CONTRIBUTING.md](../CONTRIBUTING.md) inaeleza jinsi ya kuchangia. Masahihisho ya tafsiri hii yanakaribishwa kwa Kiswahili.

## Leseni na kutaja chanzo

Maudhui yamepewa leseni ya [CC BY 4.0](../LICENSE) na msimbo leseni ya [Apache 2.0](../LICENSE-CODE). Leseni zote mbili zinataka chanzo kitajwe. Ukinakili, ukitafsiri au ukirekebisha chochote kutoka hapa, onyesha mstari huu wa kutaja chanzo mahali ambapo wasomaji wako watauona, kwa Kiingereza kama ulivyoandikwa:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Hazina zilizo katika faharasa ni mali ya waandishi wao na zinabaki na leseni zao wenyewe.
