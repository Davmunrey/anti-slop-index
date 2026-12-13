<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Šo lapu no [README angļu valodā](../README.md) tulkoja mākslīgā intelekta modelis Claude, un neviens, kam latviešu valoda ir dzimtā, to vēl nav pārbaudījis. Noteicošā ir angļu valodas versija. Ja lasāt latviski, varat [izlabot tulkojumu](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Izmaiņu pieprasījumu pārskatīšana](../examples/pr-review/) · [Izmēģiniet interaktīvo demonstrāciju](https://davmunrey.github.io/anti-slop-index/#playground) · [Atkārtojiet piemēru vai pievienojiet savu](../examples/maintenance/#replay-a-business-rule)

Rūpīgi atlasīts katalogs ar repozitorijiem, kas palīdz izvairīties no šabloniska MI satura, no tiem destilētu īsu prasmju kopums un vērtēšanas rīks, kas parāda, vai tas viss darbojas.

Tas aptver rakstīšanu, dokumentāciju, kodu, saskarnes dizainu, UI komplektus, ar kuriem strādā aģenti, lietotnes izlaišanu, diagrammas, slaidus, attēlus, video, aģentu atbilžu stilu un rīkus, kas mēra masveidā ģenerētu, šablonisku MI saturu vai pasargā no tā.

## Katalogs

Katrai jomai ir sava lapa angļu valodā ar katru ierakstu, tā aprakstu un mūsu vērtējumu par to. Vērtējums var būt kritisks, un pazīstami projekti tiek iekļauti arī tad.

- [Rakstīšana](../index/writing.md)
- [Dokumentācija](../index/docs.md)
- [Kods](../index/code.md)
- [Saskarnes dizains](../index/design.md)
- [UI komplekti un dizaina sistēmas](../index/ui-kits.md)
- [Izlaide un palaišana](../index/shipping.md)
- [Diagrammas un shēmas](../index/dataviz.md)
- [Slaidi](../index/slides.md)
- [Attēli](../index/images.md)
- [Video un animācija](../index/video.md)
- [Aģentu atbilžu stils](../index/chat-style.md)
- [Mērīšana](../index/measurement.md)
- [Aizsardzība](../index/defences.md)

[Kataloga pārskatā](../index/README.md) paskaidrots, kā lasīt ierakstu un kā ieraksti tiek atlasīti.

## Izmantojiet prasmes

Prasmes ir uzrakstītas angļu valodā. Aģents var tās ievērot, rakstot jebkurā valodā.

| Prasme | Izmantojiet, kad |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | rakstāt vai rediģējat tekstu, ko lasīs cilvēki |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | rakstāt, rediģējat vai pārskatāt kodu |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | rakstāt vai pārskatāt izstrādātājiem paredzētu dokumentāciju |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | projektējat vai veidojat tīmekļa lapu, lietotnes ekrānu vai komponentu |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | veidojat lietotni, kas sasniegs īstus lietotājus, vai lemjat, vai tā ir gatava |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | veidojat vai pārskatāt diagrammu vai shēmu |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | rakstāt vai veidojat slaidu prezentāciju |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | atbildat tērzēšanā vai aģenta sesijā |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | rakstāt uzvedni attēlu ģenerēšanas modelim, zīmējat attēlu ar kodu vai pārskatāt ģenerētu attēlu |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | veidojat video vai animācijas filmu ar kodu vai ar uzvedni video ģenerēšanas modelim |

Katra prasme ir viens Markdown fails, īsāks par 800 vārdiem, un tās avoti norādīti turpat blakus. Prasmes liek procesu pirms aizliegumiem: ar aizliegto pazīmju sarakstu vien modelis tikai pārslēdzās uz nākamo noklusējuma paradumu, tāpēc katra prasme sākas ar to, kas jādara, un beidzas ar aizsargiem pret pārmērīgu labošanu.

Claude Code vidē instalējiet tās visas kā spraudni:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Jebkurā citā aģentā ielīmējiet `SKILL.md` pamattekstu noteikumu failā, ko lasa jūsu aģents, un saglabājiet beigās autorības norādes rindu.

Prasme ir teksts, kam aģents paklausīs, tāpēc pirms instalēšanas izlasiet jebkuru prasmi, arī mūsējās. Mūsu prasmēs nav ne komandu, ne saišu ārpus šī repozitorija.

## Novērtējiet savu darbu

```bash
python3 scorer/slop_score.py draft.md
```

Vērtēšanas rīkam vajag tikai Python 3.9 vai jaunāku versiju. Tas skaita tikai virspusējas pazīmes: zems punktu skaits nenozīmē, ka darbs ir labs, un neviens punktu skaits nepasaka, kas tekstu uzrakstījis. Tajā ir vārdu izvēles un formulējumu noteikumi angļu, spāņu un vēl 31 valodai. Tekstam jebkurā citā valodā piemēro tikai pārbaudes, kas der visām valodām, piemēram, emocijzīmes virsrakstu vietā. Jaunas valodas noteikumiem vajag divus avotus, kas rakstīti šajā valodā, un ar tiem varat palīdzēt [šajā pieteikumā](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Vai tas darbojas

Katru prasmi pārbaudījām ar Claude Sonnet, izpildot katru uzvedni trīs reizes ar prasmi un bez tās. Visas atbildes esam publicējuši. Zemāks punktu skaits rāda, ka modelis ievēroja prasmi. Tas nerāda, ka lasītājiem rezultāts patīk labāk, un cilvēku veikta aklā salīdzināšana vēl nav notikusi. No atbildēm uzzinājām vairāk nekā no punktiem: bez rakstīšanai paredzētās prasmes modelis izdomāja faktus ikreiz, kad uzvednē to nebija, bet ar to atstāja redzamus robus, kas jāaizpilda. Rezultāti un to ierobežojumi ir aprakstīti [izvērtējumu lapā](../evals/README.md) angļu valodā.

## Kāpēc katalogs, nevis viens liels apvienojums

Garus noteikumu kopumus ievēro mazāk rūpīgi, un tie izmaksā vairāk. Avoti cits citam runā pretī, liela daļa no tiem ir kopijas, un licences atšķiras. Tāpēc projekts sniedz saites uz avotiem ar vērtējumu par katru, no noteikumiem, par kuriem vienojas vairāki neatkarīgi avoti, katrai jomai destilē vienu īsu prasmi un mēra, ko prasmes maina.

Avotus uzturētāja vadībā lasīja Claude aģenti, un tie neko neklonēja un nepalaida. [Lasīšanas piezīmes](../research/) ir publicētas, un nepareizs vērtējums ir kļūda, par kuru varat ziņot.

## Piedalieties

Ieguldījumi ir laipni gaidīti angļu valodā, un [CONTRIBUTING.md](../CONTRIBUTING.md) paskaidro, kā tos sniegt. Šī tulkojuma labojumi ir laipni gaidīti latviešu valodā.

## Licence un autorība

Saturs ir licencēts saskaņā ar [CC BY 4.0](../LICENSE), bet kods saskaņā ar [Apache 2.0](../LICENSE-CODE). Abas licences prasa norādīt autorību. Ja kaut ko no šejienes kopējat, tulkojat vai pielāgojat, parādiet šo autorības norādes rindu vietā, kur to redzēs jūsu lasītāji, angļu valodā tieši tā, kā tā uzrakstīta:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Katalogā iekļautie repozitoriji pieder to autoriem un saglabā savas licences.
