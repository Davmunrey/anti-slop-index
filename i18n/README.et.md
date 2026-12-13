<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Selle lehe tõlkis [ingliskeelsest README-st](../README.md) tehisintellekti mudel Claude ning ükski emakeelne kõneleja pole seda veel üle vaadanud. Aluseks on ingliskeelne versioon. Kui oskate eesti keelt, võite [tõlget parandada](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Muudatustaotluste ülevaatus](../examples/pr-review/) · [Proovige interaktiivset demo](https://davmunrey.github.io/anti-slop-index/#playground) · [Korrake näidet või lisage oma näide](../examples/maintenance/#replay-a-business-rule)

Hoolikalt valitud register hoidlatest, mis aitavad vältida tehisintellekti šabloonset väljundit, neist koondatud lühikeste oskuste kogum ja hindamistööriist, mis näitab, kas see kõik ka toimib.

See hõlmab kirjutamist, dokumentatsiooni, koodi, kasutajaliidese disaini, UI-komplekte, millega agendid ehitavad, rakenduse väljalaskmist, graafikuid, slaide, pilte, videot, agendi vastuste stiili ning tööriistu, mis mõõdavad TI šabloonset masstoodangut või kaitsevad selle eest.

## Register

Igal valdkonnal on oma ingliskeelne leht, kus on iga kirje, selle kirjeldus ja meie hinnang sellele. Hinnang võib olla kriitiline ning tuntud projektid kantakse registrisse ka siis.

- [Kirjutamine](../index/writing.md)
- [Dokumentatsioon](../index/docs.md)
- [Kood](../index/code.md)
- [Kasutajaliidese disain](../index/design.md)
- [UI-komplektid ja disainisüsteemid](../index/ui-kits.md)
- [Väljalase ja turuletoomine](../index/shipping.md)
- [Graafikud ja skeemid](../index/dataviz.md)
- [Slaidid](../index/slides.md)
- [Pildid](../index/images.md)
- [Video ja animatsioon](../index/video.md)
- [Agendi vastuste stiil](../index/chat-style.md)
- [Mõõtmine](../index/measurement.md)
- [Kaitsevahendid](../index/defences.md)

[Registri ülevaade](../index/README.md) selgitab, kuidas kirjet lugeda ja kuidas kirjeid valitakse.

## Oskuste kasutamine

Oskused on kirjutatud inglise keeles. Agent saab neid järgida, kirjutades mis tahes keeles.

| Oskus | Kasutage, kui |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | kirjutate või toimetate teksti, mida loevad inimesed |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | kirjutate, muudate või vaatate üle koodi |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | kirjutate või vaatate üle arendajatele mõeldud dokumentatsiooni |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | kujundate või ehitate veebilehte, rakenduse ekraanivaadet või komponenti |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | ehitate rakendust, mis jõuab päris kasutajateni, või otsustate, kas see on valmis |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | teete või vaatate üle graafikut või skeemi |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | kirjutate või koostate slaidiesitlust |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | vastate vestluses või agendi seansis |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | kirjutate viipa pilte loovale mudelile, joonistate koodiga pilti või vaatate üle mudeli loodud pilti |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | teete videot või animafilmi, kas koodiga või videot loovale mudelile antud viiba abil |

Iga oskus on üks alla 800 sõna pikkune Markdown-fail ja selle allikad on nimetatud kohe kõrval. Oskused seavad protsessi keeldudest ettepoole: keelatud mustrite loend üksinda viis mudeli lihtsalt järgmise vaikeharjumuse juurde, seega algab iga oskus sellest, mida teha, ja lõpeb kaitsemeetmetega ülekorrigeerimise vastu.

Claude Code'is paigaldage need kõik ühe pistikprogrammina:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Mis tahes muu agendi puhul kleepige `SKILL.md` sisu reeglifaili, mida teie agent loeb, ja jätke lõpus olev autoriviide alles.

Oskus on tekst, mida agent täidab, seega lugege iga oskus enne paigaldamist läbi, ka meie omad. Meie oskustes pole käske ega linke väljapoole seda hoidlat.

## Töö hindamine

```bash
python3 scorer/slop_score.py draft.md
```

Hindamistööriist vajab ainult Python 3.9 või uuemat versiooni. See loendab ainult pinnamustreid: madal skoor ei tähenda, et töö on hea, ja ükski skoor ei ütle, kes teksti kirjutas. Tööriistal on sõnastusreeglid inglise, hispaania ja veel 31 keele jaoks. Mis tahes muus keeles tekstile rakenduvad ainult kontrollid, mis kehtivad kõigis keeltes, näiteks emoji kasutamine pealkirjadena. Uue keele reeglite jaoks on vaja kaht samas keeles kirjutatud allikat ning nendega saate aidata [selles teemas](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Kas see toimib

Katsetasime iga oskust mudeliga Claude Sonnet: iga viipa käivitasime kolm korda nii oskusega kui ka ilma ning avaldasime kõik vastused. Madalam skoor näitab, et mudel järgis oskust. See ei näita, et lugejad eelistavad tulemust, ning inimeste tehtud pimevõrdlust pole veel korraldatud. Vastuste lugemisest selgus rohkem kui skooridest: ilma kirjutamise jaoks mõeldud oskuseta mõtles mudel fakte välja alati, kui viip neid ei andnud, oskusega aga jättis nähtavad lüngad, mida täita. Tulemused ja nende piirangud on kirjas ingliskeelsel [katsete lehel](../evals/README.md).

## Miks register, mitte kõik üheks kokku liidetud

Pikki reeglistikke järgitakse vähem täpselt ja need on kulukamad. Allikad on omavahel vastuolus, suur osa neist on koopiad ja litsentsid erinevad. Seetõttu viitab projekt allikatele ja annab igaühe kohta hinnangu, koondab reeglitest, milles mitu sõltumatut allikat on ühel meelel, iga valdkonna jaoks ühe lühikese oskuse ning mõõdab, mida oskused muudavad.

Lugemise tegid hooldaja juhendamisel Claude'i agendid, kes ei kloonind ega käivitanud midagi. [Lugemismärkmed](../research/) on avaldatud ja vale hinnang on viga, millest saate teada anda.

## Kaasaaitamine

Kaastöö on teretulnud inglise keeles ja [CONTRIBUTING.md](../CONTRIBUTING.md) selgitab, kuidas seda teha. Selle tõlke parandused on teretulnud eesti keeles.

## Litsents ja autoriviide

Sisu on avaldatud litsentsi [CC BY 4.0](../LICENSE) ja kood litsentsi [Apache 2.0](../LICENSE-CODE) alusel. Mõlemad nõuavad autorile viitamist. Kui kopeerite, tõlgite või kohandate siit midagi, näidake seda autoriviidet seal, kus teie lugejad seda näevad, inglise keeles ja täpselt nii, nagu see on kirjutatud:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Registris olevad hoidlad kuuluvad nende autoritele ja neile kehtivad nende endi litsentsid.
