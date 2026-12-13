<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, model AI, přeložil tuto stránku z [anglického README](../README.md) a zatím ji nezkontroloval žádný rodilý mluvčí. Závazná je anglická verze. Pokud umíte česky, můžete [opravit překlad](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Kontrola pull requestů](../examples/pr-review/) · [Vyzkoušejte interaktivní ukázku](https://davmunrey.github.io/anti-slop-index/#playground) · [Zopakujte příklad nebo přidejte vlastní](../examples/maintenance/#replay-a-business-rule)

Pečlivě sestavený index repozitářů, které vám pomohou vyhnout se šablonovitému výstupu AI, sada krátkých dovedností odvozených z nich a hodnoticí skript, který ukáže, jestli z toho něco funguje.

Pokrývá psaní, dokumentaci, kód, návrh rozhraní, UI kity, se kterými agenti pracují, vydání aplikace, grafy, prezentace, obrázky, video, styl odpovědí agentů a nástroje, které měří šablonovitost obsahu z AI nebo před ní chrání.

## Index

Každá oblast má vlastní stránku v angličtině, kde najdete všechny položky, u každé popis toho, co dělá, a naše hodnocení. Hodnocení může být kritické a známé projekty uvádíme i v takovém případě.

- [Psaní](../index/writing.md)
- [Dokumentace](../index/docs.md)
- [Kód](../index/code.md)
- [Návrh rozhraní](../index/design.md)
- [UI kity a designové systémy](../index/ui-kits.md)
- [Vydání a spuštění](../index/shipping.md)
- [Grafy a diagramy](../index/dataviz.md)
- [Prezentace](../index/slides.md)
- [Obrázky](../index/images.md)
- [Video a animace](../index/video.md)
- [Styl odpovědí agentů](../index/chat-style.md)
- [Měření](../index/measurement.md)
- [Obrana](../index/defences.md)

[Přehled indexu](../index/README.md) vysvětluje, jak položky číst a podle čeho je vybíráme.

## Použití dovedností

Dovednosti jsou napsané anglicky. Agent se jimi může řídit při psaní v libovolném jazyce.

| Dovednost | Použijte ji, když |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | píšete nebo upravujete text, který budou číst lidé |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | píšete, upravujete nebo revidujete kód |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | píšete nebo kontrolujete dokumentaci pro vývojáře |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | navrhujete nebo stavíte webovou stránku, obrazovku aplikace nebo komponentu |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | stavíte aplikaci, ke které se dostanou skuteční uživatelé, nebo rozhodujete, jestli je připravená |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | vytváříte nebo kontrolujete graf či diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | píšete nebo sestavujete prezentaci |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | odpovídáte v chatu nebo v relaci agenta |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | píšete zadání pro model generující obrázky, kreslíte obrázek pomocí kódu nebo kontrolujete vygenerovaný obrázek |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | vytváříte video nebo animovaný film, ať už pomocí kódu, nebo zadáním pro model generující video |

Každá dovednost je jeden soubor Markdown o méně než 800 slovech a zdroje má uvedené hned vedle. Dovednosti dávají postupu přednost před zákazy: samotný seznam zakázaných vzorců jen posunul model k jeho dalšímu výchozímu zvyku, proto každá dovednost začíná tím, co dělat, a končí pojistkami proti sklouznutí do opačného extrému.

V Claude Code je nainstalujte všechny jako plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

V jakémkoli jiném agentovi vložte text souboru `SKILL.md` do souboru s pravidly, který váš agent čte, a na konci ponechte řádek s uvedením autorství.

Dovednost je text, který bude agent poslouchat, takže si každou před instalací přečtěte, včetně těch našich. Naše neobsahují žádné příkazy ani odkazy mimo tento repozitář.

## Ohodnoťte svou práci

```bash
python3 scorer/slop_score.py draft.md
```

Hodnoticí skript potřebuje jen Python 3.9 nebo novější, nic dalšího. Počítá pouze povrchové vzorce: nízké skóre neznamená, že je práce dobrá, a žádné skóre neříká, kdo text napsal. Má pravidla pro formulace v angličtině, španělštině a 31 dalších jazycích. Texty v ostatních jazycích projdou jen kontrolami, které platí pro všechny jazyky, například emoji použité jako nadpisy. Pravidla pro nový jazyk vyžadují dva zdroje napsané v tomto jazyce a pomoci s nimi můžete v [tomto issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funguje to?

Každou dovednost jsme vyzkoušeli na modelu Claude Sonnet s ní i bez ní, třikrát pro každé zadání, a zveřejnili jsme všechny odpovědi. Nižší skóre ukazuje, že se model dovedností řídil. Neukazuje, že čtenáři dávají výsledku přednost, a slepé srovnání, ve kterém by hodnotili lidé, zatím neproběhlo. Čtení odpovědí nás naučilo víc než skóre: bez dovednosti pro psaní si model vymýšlel fakta pokaždé, když zadání žádná neobsahovalo, a s ní nechával viditelná místa k doplnění. [Stránka s evaluacemi](../evals/README.md), v angličtině, uvádí výsledky i jejich limity.

## Proč index, a ne jedna velká kompilace?

Dlouhé sady pravidel se dodržují méně důsledně a stojí víc. Zdroje si navzájem odporují, velkou část tvoří kopie a licence se liší. Proto projekt odkazuje na zdroje a každý hodnotí, pro každou oblast odvozuje jednu krátkou dovednost z pravidel, na kterých se shoduje několik nezávislých zdrojů, a měří, co dovednosti mění.

Zdroje četli agenti Claude pod vedením správce projektu a nic neklonovali ani nespouštěli. [Poznámky z četby](../research/) jsou zveřejněné a chybné hodnocení můžete nahlásit jako chybu.

## Přispívání

Příspěvky vítáme v angličtině a [CONTRIBUTING.md](../CONTRIBUTING.md) vysvětluje, jak na to. Opravy tohoto překladu vítáme v češtině.

## Licence a uvedení autorství

Obsah je dostupný pod licencí [CC BY 4.0](../LICENSE) a kód pod licencí [Apache 2.0](../LICENSE-CODE). Obě vyžadují uvedení autorství. Pokud odsud cokoli kopírujete, překládáte nebo upravujete, uveďte tento řádek s uvedením autorství tam, kde ho uvidí vaši čtenáři, v angličtině a přesně v tomto znění:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repozitáře v indexu patří svým autorům a zůstávají pod vlastními licencemi.
