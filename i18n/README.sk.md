<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, model AI, preložil túto stránku z [anglického README](../README.md) a zatiaľ ju neskontroloval žiadny rodený hovoriaci. Záväzná je anglická verzia. Ak viete po slovensky, môžete [opraviť preklad](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Kontrola pull requestov](../examples/pr-review/) · [Vyskúšajte interaktívnu ukážku](https://davmunrey.github.io/anti-slop-index/#playground) · [Zopakujte príklad alebo pridajte vlastný](../examples/maintenance/#replay-a-business-rule)

Starostlivo zostavený index repozitárov, ktoré vám pomôžu vyhnúť sa šablónovitému výstupu AI, sada krátkych zručností odvodených z nich a hodnotiaci skript, ktorý ukáže, či z toho niečo funguje.

Pokrýva písanie, dokumentáciu, kód, návrh rozhraní, UI kity, s ktorými agenti pracujú, vydanie aplikácie, grafy, prezentácie, obrázky, video, štýl odpovedí agentov a nástroje, ktoré merajú šablónovitosť obsahu z AI alebo pred ňou chránia.

## Index

Každá oblasť má vlastnú stránku v angličtine, kde nájdete všetky položky, pri každej opis toho, čo robí, a naše hodnotenie. Hodnotenie môže byť kritické a známe projekty uvádzame aj v takom prípade.

- [Písanie](../index/writing.md)
- [Dokumentácia](../index/docs.md)
- [Kód](../index/code.md)
- [Návrh rozhraní](../index/design.md)
- [UI kity a dizajnové systémy](../index/ui-kits.md)
- [Vydanie a spustenie](../index/shipping.md)
- [Grafy a diagramy](../index/dataviz.md)
- [Prezentácie](../index/slides.md)
- [Obrázky](../index/images.md)
- [Video a animácia](../index/video.md)
- [Štýl odpovedí agentov](../index/chat-style.md)
- [Meranie](../index/measurement.md)
- [Obrana](../index/defences.md)

[Prehľad indexu](../index/README.md) vysvetľuje, ako položky čítať a podľa čoho ich vyberáme.

## Používanie zručností

Zručnosti sú napísané po anglicky. Agent sa nimi môže riadiť pri písaní v ľubovoľnom jazyku.

| Zručnosť | Použite ju, keď |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | píšete alebo upravujete text, ktorý budú čítať ľudia |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | píšete, upravujete alebo revidujete kód |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | píšete alebo kontrolujete dokumentáciu pre vývojárov |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | navrhujete alebo staviate webovú stránku, obrazovku aplikácie alebo komponent |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | staviate aplikáciu, ku ktorej sa dostanú skutoční používatelia, alebo rozhodujete, či je pripravená |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | vytvárate alebo kontrolujete graf či diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | píšete alebo zostavujete prezentáciu |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | odpovedáte v chate alebo v relácii agenta |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | píšete zadanie pre model generujúci obrázky, kreslíte obrázok pomocou kódu alebo kontrolujete vygenerovaný obrázok |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | vytvárate video alebo animovaný film, či už pomocou kódu, alebo zadaním pre model generujúci video |

Každá zručnosť je jeden súbor Markdown s menej ako 800 slovami a zdroje má uvedené hneď vedľa. Zručnosti uprednostňujú postup pred zákazmi: samotný zoznam zakázaných vzorov len posunul model k jeho ďalšiemu predvolenému návyku, preto každá zručnosť začína tým, čo robiť, a končí poistkami proti skĺznutiu do opačného extrému.

V Claude Code ich nainštalujte všetky ako plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

V akomkoľvek inom agentovi vložte text súboru `SKILL.md` do súboru s pravidlami, ktorý váš agent číta, a na konci ponechajte riadok s uvedením autorstva.

Zručnosť je text, ktorý bude agent poslúchať, takže si každú pred inštaláciou prečítajte, vrátane tých našich. Naše neobsahujú žiadne príkazy ani odkazy mimo tohto repozitára.

## Ohodnoťte svoju prácu

```bash
python3 scorer/slop_score.py draft.md
```

Hodnotiaci skript potrebuje iba Python 3.9 alebo novší, nič iné. Počíta len povrchové vzory: nízke skóre neznamená, že je práca dobrá, a žiadne skóre nehovorí, kto text napísal. Má pravidlá pre formulácie v angličtine, španielčine a 31 ďalších jazykoch. Texty v ostatných jazykoch prejdú len kontrolami, ktoré platia vo všetkých jazykoch, napríklad emoji použité ako nadpisy. Pravidlá pre nový jazyk vyžadujú dva zdroje napísané v tom jazyku a pomôcť s nimi môžete v [tomto issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funguje to?

Každú zručnosť sme vyskúšali na modeli Claude Sonnet s ňou aj bez nej, trikrát pre každé zadanie, a zverejnili sme všetky odpovede. Nižšie skóre ukazuje, že sa model zručnosťou riadil. Neukazuje, že čitatelia dávajú výsledku prednosť, a slepé porovnanie, v ktorom by hodnotili ľudia, sa zatiaľ neuskutočnilo. Čítanie odpovedí nás naučilo viac než skóre: bez zručnosti na písanie si model vymýšľal fakty vždy, keď ich zadanie neobsahovalo, a s ňou nechával viditeľné miesta na doplnenie. [Stránka s evaluáciami](../evals/README.md), v angličtine, uvádza výsledky aj ich obmedzenia.

## Prečo index, a nie jedna veľká kompilácia?

Dlhé sady pravidiel sa dodržiavajú menej dôsledne a stoja viac. Zdroje si navzájom odporujú, veľkú časť tvoria kópie a licencie sa líšia. Preto projekt odkazuje na zdroje a každý hodnotí, pre každú oblasť odvodzuje jednu krátku zručnosť z pravidiel, na ktorých sa zhoduje niekoľko nezávislých zdrojov, a meria, čo zručnosti menia.

Zdroje čítali agenti Claude pod vedením správcu projektu a nič neklonovali ani nespúšťali. [Poznámky z čítania](../research/) sú zverejnené a chybné hodnotenie môžete nahlásiť ako chybu.

## Prispievanie

Príspevky vítame v angličtine a [CONTRIBUTING.md](../CONTRIBUTING.md) vysvetľuje, ako na to. Opravy tohto prekladu vítame v slovenčine.

## Licencia a uvedenie autorstva

Obsah je dostupný pod licenciou [CC BY 4.0](../LICENSE) a kód pod licenciou [Apache 2.0](../LICENSE-CODE). Obe vyžadujú uvedenie autorstva. Ak odtiaľto čokoľvek kopírujete, prekladáte alebo upravujete, uveďte tento riadok s uvedením autorstva tam, kde ho uvidia vaši čitatelia, po anglicky a presne v tomto znení:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repozitáre v indexe patria svojim autorom a zostávajú pod vlastnými licenciami.
