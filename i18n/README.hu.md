<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Ezt az oldalt Claude, egy MI-modell, fordította le az [angol nyelvű README](../README.md) alapján, és anyanyelvi beszélő még nem ellenőrizte. A mérvadó az angol változat. Ha tudsz magyarul, [kijavíthatod a fordítást](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Pull requestek ellenőrzése](../examples/pr-review/) · [Próbáld ki az interaktív demót](https://davmunrey.github.io/anti-slop-index/#playground) · [Ismételd meg a példát, vagy adj hozzá sajátot](../examples/maintenance/#replay-a-business-rule)

A sablonos, MI által gyártott tartalom elkerülését segítő repozitóriumok válogatott jegyzéke, egy sor belőlük leszűrt rövid készség és egy pontozó szkript, amely megmutatja, működik-e ebből bármi.

Kiterjed az írásra, a dokumentációra, a kódra, a felülettervezésre, az ügynökök által használt UI-készletekre, az alkalmazások kiadására, a grafikonokra, a prezentációkra, a képekre, a videóra, az ügynökök válaszstílusára, valamint azokra az eszközökre, amelyek mérik a futószalagon gyártott MI-tartalmat, illetve védenek ellene.

## Az index

Minden területnek saját, angol nyelvű oldala van, ahol minden bejegyzésnél ott áll, mit csinál, és hogyan értékeljük. Az értékelés lehet kritikus is, a jól ismert projekteket ilyenkor is felvesszük.

- [Írás](../index/writing.md)
- [Dokumentáció](../index/docs.md)
- [Kód](../index/code.md)
- [Felülettervezés](../index/design.md)
- [UI-készletek és dizájnrendszerek](../index/ui-kits.md)
- [Kiadás és bevezetés](../index/shipping.md)
- [Grafikonok és diagramok](../index/dataviz.md)
- [Prezentációk](../index/slides.md)
- [Képek](../index/images.md)
- [Videó és animáció](../index/video.md)
- [Ügynöki válaszstílus](../index/chat-style.md)
- [Mérés](../index/measurement.md)
- [Védekezés](../index/defences.md)

Az [index áttekintése](../index/README.md) elmagyarázza, hogyan érdemes olvasni egy bejegyzést, és hogyan válogatjuk a bejegyzéseket.

## A készségek használata

A készségek angolul íródtak. Az ügynök akármilyen nyelven ír is, követheti őket.

| Készség | Akkor használd, ha |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | olyan szöveget írsz vagy szerkesztesz, amelyet emberek fognak olvasni |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | kódot írsz, szerkesztesz vagy nézel át |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | fejlesztői dokumentációt írsz vagy nézel át |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | weboldalt, alkalmazásképernyőt vagy komponenst tervezel vagy építesz |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | olyan alkalmazást építesz, amelyhez valódi felhasználók is eljutnak, vagy azt döntöd el, kész-e |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | grafikont vagy diagramot készítesz vagy nézel át |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | prezentációt írsz vagy állítasz össze |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | chatben vagy ügynöki munkamenetben válaszolsz |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | promptot írsz egy képgeneráló modellnek, kóddal rajzolsz képet, vagy generált képet nézel át |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | videót vagy animációs filmet készítesz, akár kóddal, akár egy videógeneráló modellnek adott prompttal |

Minden készség egyetlen, 800 szónál rövidebb Markdown-fájl, mellette a források megjelölésével. A készségek a folyamatot a tiltások elé helyezik: a tiltott minták puszta listája a modellt csak a következő megszokott megoldása felé terelte, ezért minden készség azzal kezdődik, mit kell tenni, és azzal zárul, hogyan ne essen át a modell a ló túloldalára.

A Claude Code-ban telepítsd mindet bővítményként:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Bármely más ügynökben másold be egy `SKILL.md` szövegét abba a szabályfájlba, amelyet az ügynököd olvas, és a végén hagyd meg a forrásmegjelölő sort.

A készség olyan szöveg, amelynek az ügynök engedelmeskedni fog, ezért telepítés előtt olvasd el, a mieinket is. A mieink nem tartalmaznak parancsokat, és ezen a repozitóriumon kívülre mutató hivatkozásokat sem.

## Pontozd a munkádat

```bash
python3 scorer/slop_score.py draft.md
```

A pontozó szkripthez csak Python 3.9 vagy újabb kell, semmi más. Kizárólag felszíni mintákat számol: az alacsony pontszám nem jelenti, hogy a munka jó, és egyetlen pontszámból sem derül ki, ki írta a szöveget. Angol, spanyol és további 31 nyelvre vannak szóhasználati szabályai. Más nyelvű szövegre csak azok az ellenőrzések vonatkoznak, amelyek minden nyelvben érvényesek, például a címsorként használt emojik. Egy új nyelv szabályaihoz két, az adott nyelven írt forrás kell, és a kidolgozásukban [ebben a jegyben](https://github.com/Davmunrey/anti-slop-index/issues/11) segíthetsz.

## Működik?

Minden készséget kipróbáltunk a Claude Sonnet modellen, vele és nélküle is, promptonként háromszor, és minden választ közzétettünk. Az alacsonyabb pontszám azt mutatja, hogy a modell követte a készséget. Azt nem mutatja, hogy az olvasók jobbnak tartják az eredményt, és emberekkel végzett vak összehasonlítás még nem készült. A válaszok elolvasásából többet tanultunk, mint a pontszámokból: az írási készség nélkül a modell tényeket talált ki, valahányszor a prompt nem adott meg egyet sem, vele viszont jól látható, kitöltendő hézagokat hagyott. Az [értékelések oldala](../evals/README.md), angolul, bemutatja az eredményeket és a korlátaikat.

## Miért index, és nem egyetlen nagy összevont gyűjtemény?

A hosszú szabálygyűjteményeket kevésbé pontosan követik, és többe is kerülnek. A források ellentmondanak egymásnak, nagy részük másolat, és a licencek is eltérnek. Ezért a projekt hivatkozik a forrásokra, mindegyikről értékelést ad, minden területhez egyetlen rövid készséget szűr le azokból a szabályokból, amelyekben több független forrás egyetért, és méri, mit változtatnak a készségek.

A forrásokat Claude-ügynökök olvasták el a karbantartó irányításával, és semmit sem klónoztak, sem futtattak. Az [olvasási jegyzetek](../research/) nyilvánosak, a téves értékelést pedig hibaként jelentheted.

## Közreműködés

Hozzájárulásokat angolul várunk, a menetüket a [CONTRIBUTING.md](../CONTRIBUTING.md) írja le. Ennek a fordításnak a javításait magyarul várjuk.

## Licenc és forrásmegjelölés

A tartalomra a [CC BY 4.0](../LICENSE), a kódra az [Apache 2.0](../LICENSE-CODE) licenc vonatkozik. Mindkettő megköveteli a forrás megjelölését. Ha innen bármit lemásolsz, lefordítasz vagy átdolgozol, tüntesd fel ezt a forrásmegjelölő sort ott, ahol az olvasóid látni fogják, angolul, szó szerint így:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Az indexben szereplő repozitóriumok a szerzőiké, és megtartják saját licencüket.
