<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Šį puslapį iš [README anglų kalba](../README.md) išvertė dirbtinio intelekto modelis Claude, o gimtakalbis jo dar netikrino. Pagrindinė yra angliškoji versija. Jei skaitote lietuviškai, galite [pataisyti vertimą](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Pakeitimų užklausų peržiūra](../examples/pr-review/) · [Išbandykite interaktyvią demonstraciją](https://davmunrey.github.io/anti-slop-index/#playground) · [Pakartokite pavyzdį arba pateikite savo](../examples/maintenance/#replay-a-business-rule)

Kruopščiai atrinktų saugyklų, padedančių išvengti šabloniško DI turinio, rodyklė, iš jų išgrynintų trumpų įgūdžių rinkinys ir vertinimo įrankis, parodantis, ar visa tai veikia.

Rodyklė apima rašymą, dokumentaciją, kodą, sąsajos dizainą, UI rinkinius, su kuriais kuria agentai, programėlės išleidimą, grafikus, skaidres, vaizdus, vaizdo įrašus, agentų atsakymų stilių ir įrankius, kurie matuoja masiškai generuojamą šablonišką DI turinį arba nuo jo apsaugo.

## Rodyklė

Kiekviena sritis turi atskirą puslapį anglų kalba, kuriame pateiktas kiekvienas įrašas, ką jis daro, ir mūsų vertinimas. Vertinimas gali būti kritiškas, o žinomi projektai įtraukiami net ir tada.

- [Rašymas](../index/writing.md)
- [Dokumentacija](../index/docs.md)
- [Kodas](../index/code.md)
- [Sąsajos dizainas](../index/design.md)
- [UI rinkiniai ir dizaino sistemos](../index/ui-kits.md)
- [Išleidimas ir pristatymas](../index/shipping.md)
- [Grafikai ir diagramos](../index/dataviz.md)
- [Skaidrės](../index/slides.md)
- [Vaizdai](../index/images.md)
- [Vaizdo įrašai ir animacija](../index/video.md)
- [Agentų atsakymų stilius](../index/chat-style.md)
- [Matavimas](../index/measurement.md)
- [Apsaugos priemonės](../index/defences.md)

[Rodyklės apžvalgoje](../index/README.md) paaiškinta, kaip skaityti įrašą ir kaip įrašai atrenkami.

## Naudokite įgūdžius

Įgūdžiai parašyti anglų kalba. Agentas gali jų laikytis rašydamas bet kuria kalba.

| Įgūdis | Naudokite, kai |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | rašote ar redaguojate tekstą, kurį skaitys žmonės |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | rašote, redaguojate ar peržiūrite kodą |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | rašote ar peržiūrite programuotojams skirtą dokumentaciją |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | projektuojate ar kuriate tinklalapį, programėlės ekraną ar komponentą |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | kuriate programėlę, kurią pasieks tikri naudotojai, arba sprendžiate, ar ji parengta |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | kuriate ar peržiūrite grafiką ar diagramą |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | rašote ar kuriate skaidrių pateiktį |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | atsakinėjate pokalbyje ar agento sesijoje |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | rašote užklausą vaizdus generuojančiam modeliui, piešiate paveikslėlį kodu ar peržiūrite sugeneruotą vaizdą |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | kuriate vaizdo įrašą ar animacinį filmą kodu arba pateikdami užklausą vaizdo įrašus generuojančiam modeliui |

Kiekvienas įgūdis yra vienas Markdown failas, trumpesnis nei 800 žodžių, o šalia jo nurodyti jo šaltiniai. Įgūdžiuose procesas eina pirma draudimų: vien draudžiamų šablonų sąrašas tik pastūmėjo modelį prie kito numatytojo įpročio, todėl kiekvienas įgūdis prasideda nuo to, ką daryti, ir baigiasi apsaugomis nuo perteklinio taisymo.

Claude Code aplinkoje įdiekite juos visus kaip papildinį:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Bet kuriame kitame agente įklijuokite `SKILL.md` turinį į taisyklių failą, kurį skaito jūsų agentas, o pabaigoje esančią autorystės nuorodos eilutę palikite.

Įgūdis yra tekstas, kurio agentas klausys, todėl prieš diegdami bet kurį įgūdį, taip pat ir mūsų, jį perskaitykite. Mūsų įgūdžiuose nėra nei komandų, nei nuorodų už šios saugyklos ribų.

## Įvertinkite savo darbą

```bash
python3 scorer/slop_score.py draft.md
```

Vertinimo įrankiui reikia tik Python 3.9 ar naujesnės versijos. Jis skaičiuoja tik paviršinius šablonus: mažas balas nereiškia, kad darbas geras, ir joks balas nepasako, kas parašė tekstą. Įrankis turi formuluočių taisykles anglų, ispanų ir dar 31 kalbos tekstams. Tekstams kitomis kalbomis taikomi tik visoms kalboms tinkantys patikrinimai, pavyzdžiui, jaustukai vietoje antraščių. Naujos kalbos taisyklėms reikia dviejų ta kalba parašytų šaltinių. Prie jų galite prisidėti [šioje temoje](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Ar tai veikia

Kiekvieną įgūdį išbandėme su Claude Sonnet modeliu: kiekvieną užklausą vykdėme po tris kartus su įgūdžiu ir be jo, o visus atsakymus paskelbėme. Mažesnis balas rodo, kad modelis laikėsi įgūdžio. Jis nerodo, kad skaitytojams rezultatas patinka labiau, o aklojo palyginimo su žmonėmis dar neatlikome. Iš atsakymų sužinojome daugiau nei iš balų: be rašymui skirto įgūdžio modelis išsigalvodavo faktus kaskart, kai užklausoje jų nebūdavo, o su juo palikdavo matomas spragas, kurias reikia užpildyti. Rezultatai ir jų ribotumai pateikti [bandymų puslapyje](../evals/README.md) anglų kalba.

## Kodėl rodyklė, o ne viskas sujungta į vieną

Ilgų taisyklių rinkinių laikomasi ne taip tiksliai, be to, jie kainuoja daugiau. Šaltiniai vienas kitam prieštarauja, didelė jų dalis yra kopijos, o licencijos skiriasi. Todėl projektas pateikia nuorodas į šaltinius ir kiekvieną jų įvertina, iš taisyklių, dėl kurių sutaria keli nepriklausomi šaltiniai, kiekvienai sričiai išgrynina po vieną trumpą įgūdį ir matuoja, ką įgūdžiai pakeičia.

Šaltinius skaitė Claude agentai, vadovaujami prižiūrėtojo, ir jie nieko neklonavo ir nieko nepaleido. [Skaitymo užrašai](../research/) paskelbti, o neteisingas vertinimas yra klaida, apie kurią galite pranešti.

## Prisidėkite

Prisidėti kviečiame anglų kalba, o kaip tai padaryti, paaiškinta [CONTRIBUTING.md](../CONTRIBUTING.md) faile. Šio vertimo pataisymų laukiame lietuvių kalba.

## Licencija ir autorystė

Turinys platinamas pagal [CC BY 4.0](../LICENSE) licenciją, o kodas pagal [Apache 2.0](../LICENSE-CODE). Abi licencijos reikalauja nurodyti autorystę. Jei ką nors iš čia kopijuojate, verčiate ar pritaikote, parodykite šią autorystės nuorodos eilutę ten, kur ją matys jūsų skaitytojai, angliškai ir tiksliai taip, kaip parašyta:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Rodyklėje esančios saugyklos priklauso savo autoriams, ir joms galioja jų pačių licencijos.
