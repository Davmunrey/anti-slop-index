<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Adimen artifizialeko eredu batek [ingelesezko README fitxategia](../README.md) euskaratu du. Oraindik ez du euskara ama-hizkuntza duen inork berrikusi. Ingelesezko bertsioa da erreferentzia. Euskaraz badakizu, [itzulpena zuzendu](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml) dezakezu.

[Pull requestak berrikusi](../examples/pr-review/) · [Probatu demo interaktiboa](https://davmunrey.github.io/anti-slop-index/#playground) · [Errepikatu adibidea edo gehitu zeurea](../examples/maintenance/#replay-a-business-rule)

Adimen artifizialak sortzen dituen edukiak beti berdintsuak izan ez daitezen, hainbat biltegi hautatu ditugu. Horietan oinarrituta, agenteentzako gida laburrak (skill izenekoak) prestatu ditugu. Gidek zer eragin duten ikusteko, zure lanari puntuazioa ematen dion tresna bat ere baduzu.

Aurkibidean testugintza, dokumentazioa, kodea, interfazeen diseinua, agenteek interfazeak sortzeko erabiltzen dituzten osagai multzoak, aplikazioak argitaratzea, grafikoak, diapositibak, irudiak, bideoak eta agenteen erantzunen estiloa landu ditugu. Eduki generikoen presentzia neurtzeko eta horietatik babesteko tresnak ere bildu ditugu.

## Aurkibidea

Arlo bakoitzak bere orria du ingelesez. Bertan, sarrera guztietan azaltzen dugu proiektuak zertarako balio duen eta zer iruditzen zaigun. Proiektu ezagunak ere jaso ditugu, baita gure balorazioa txarra denean ere.

- [Testugintza](../index/writing.md)
- [Dokumentazioa](../index/docs.md)
- [Kodea](../index/code.md)
- [Interfazeen diseinua](../index/design.md)
- [Interfazeetarako osagai multzoak eta diseinu-sistemak](../index/ui-kits.md)
- [Argitalpena eta aurkezpena](../index/shipping.md)
- [Grafikoak eta diagramak](../index/dataviz.md)
- [Diapositibak](../index/slides.md)
- [Irudiak](../index/images.md)
- [Bideoa eta animazioa](../index/video.md)
- [Agenteen erantzunen estiloa](../index/chat-style.md)
- [Neurketa](../index/measurement.md)
- [Babes-neurriak](../index/defences.md)

[Aurkibidearen aurkezpenean](../index/README.md) azaldu dugu sarrerak nola irakurri eta nola hautatzen ditugun.

## Gidak nola erabili

Gidak ingelesez idatzita daude. Agenteak edozein hizkuntzatan idazteko erabil ditzake.

| Gida | Zertarako erabili |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | pertsonek irakurriko dituzten testuak idazteko edo editatzeko |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | kodea idazteko, aldatzeko edo berrikusteko |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | garatzaileentzako dokumentazioa idazteko edo berrikusteko |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | web-orri bat, aplikazio bateko pantaila bat edo osagai bat diseinatzeko edo sortzeko |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | benetako erabiltzaileentzako aplikazio bat garatzeko edo argitaratzeko prest dagoen erabakitzeko |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | grafiko edo diagrama bat egiteko edo berrikusteko |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | diapositiba bidezko aurkezpen bat idazteko edo osatzeko |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | txat batean edo agente batekin egindako saio batean erantzuteko |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | irudiak sortzen dituen eredu bati argibideak idazteko, kode bidez marrazteko edo sortutako irudi bat berrikusteko |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | bideo bat edo animazio-film bat egiteko, dela kode bidez, dela bideoak sortzen dituen eredu bati argibideak emanez |

Gida bakoitza 800 hitz baino gutxiagoko Markdown fitxategi bakarra da. Alboan ditu iturrien erreferentziak. Ereduari debekatutako moldeen zerrenda hutsa ematen genionean, ohiko beste molde batera jotzen zuen. Horregatik, gida bakoitzaren hasieran zer egin azaltzen dugu, eta amaieran, gehiegi ez zuzentzeko aholkuak ematen ditugu.

Claude Code erabiltzen baduzu, gida guztiak plugin bakar gisa instalatu ditzakezu komando honekin.

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Beste agente bat erabiltzen baduzu, itsatsi `SKILL.md` fitxategiaren gorputza agenteak irakurtzen duen arau-fitxategian. Utzi bere horretan amaieran egileak aipatzen dituen lerroa.

Agenteak gidako argibideak beteko ditu. Irakurri gida bakoitza instalatu aurretik, baita gureak ere. Gure gidek ez dute komandorik, ezta biltegi honetatik kanpoko estekarik ere.

## Nola eman puntuazioa zure lanari

```bash
python3 scorer/slop_score.py draft.md
```

Python 3.9 edo berriagoa besterik ez duzu behar. Tresnak azalean ikusten diren ezaugarriak baino ez ditu zenbatzen. Puntuazio baxuak ez du esan nahi lana ona denik, eta puntuazioak ez du adierazten testua nork idatzi duen. Ingelesez, gaztelaniaz eta beste 31 hizkuntzatan idazteko arauak ditu. Gainerako hizkuntzetan, hizkuntza guztietarako balio duten egiaztapenak baino ez ditu egiten. Adibidez, emojiak izenburu gisa erabili diren begiratzen du. Hizkuntza berri baterako arauak gehitzeko, hizkuntza horretan idatzitako bi iturri behar dira. [Hemen](https://github.com/Davmunrey/anti-slop-index/issues/11) lagundu dezakezu.

## Ba al dute eraginik gidek?

Claude Sonnet ereduan probatu dugu gida bakoitza. Eskaera bakoitza hiru aldiz egin dugu gidarekin eta beste hiru aldiz gidarik gabe. Erantzun guztiak argitaratu ditugu. Puntuazio baxuagoak adierazten du ereduak gidari jarraitu diola. Ez digu esaten irakurleek emaitza hori nahiago duten. Oraindik ez dugu itsu-itsuko konparaziorik egin irakurleekin. Erantzunak irakurrita gehiago ikasi dugu puntuazioei begiratuta baino. Testugintzako gidarik gabe, eskaeran daturik ematen ez genion bakoitzean, ereduak asmatu egiten zituen. Gida erabilita, berriz, hutsuneak agerian uzten zituen, gero betetzeko. [Ebaluazioen orrian](../evals/README.md) azaldu ditugu emaitzak eta haien mugak, ingelesez.

## Zergatik aurkibide bat, dena bateratu beharrean?

Arau-zerrenda luzeak erabiltzea garestiagoa da, eta ereduek ez dituzte hain zorrotz betetzen. Iturriak elkarren aurka doaz batzuetan, asko beste batzuen kopiak dira eta lizentziak desberdinak dira. Horregatik, iturri bakoitzaren esteka eta gure balorazioa ematen ditugu. Hainbat iturri independentetan agertzen diren arauekin gida labur bat prestatzen dugu arlo bakoitzerako. Ondoren, gida erabiltzeak zer aldatzen duen neurtzen dugu.

Claude agenteek irakurri zituzten materialak, proiektuaren arduradunaren gidaritzapean. Ez zuten ezer klonatu edo exekutatu. [Irakurketa-oharrak](../research/) argitaratu ditugu. Balorazioren bat okerra bada, akatsaren berri eman diezagukezu.

## Nola lagundu

Egin ekarpenak ingelesez. [CONTRIBUTING.md](../CONTRIBUTING.md) fitxategian azaldu dugu nola egin. Itzulpen honen zuzenketak euskaraz bidal ditzakezu.

## Lizentziak eta egiletza

Edukiak [CC BY 4.0](../LICENSE) lizentziapean argitaratzen dira, eta kodea, [Apache 2.0](../LICENSE-CODE) lizentziapean. Bi lizentziek eskatzen dute egiletza aitortzea. Hemengo zerbait kopiatzen, itzultzen edo moldatzen baduzu, jarri hurrengo lerroa irakurleek ikusteko moduko leku batean, ingelesez eta hitzez hitz.

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Aurkibideko biltegiak beren egileenak dira, eta bakoitzak bere lizentziari eusten dio.
