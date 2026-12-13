<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Ovu je stranicu s [README-a na engleskom](../README.md) preveo Claude, model umjetne inteligencije, i još je nije provjerio nijedan izvorni govornik. Mjerodavna je engleska inačica. Ako čitate hrvatski, možete [ispraviti prijevod](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Pregled zahtjeva za spajanje](../examples/pr-review/) · [Isprobajte interaktivni demo](https://davmunrey.github.io/anti-slop-index/#playground) · [Ponovite primjer ili dodajte svoj](../examples/maintenance/#replay-a-business-rule)

Odabrani katalog repozitorija koji vam pomažu izbjeći šablonski sadržaj umjetne inteligencije, skup kratkih vještina izvedenih iz njih i skripta za ocjenjivanje koja pokazuje radi li išta od toga.

Projekt obuhvaća tekstove, dokumentaciju, kod, dizajn sučelja, UI komplete s kojima rade agenti, objavu aplikacija, grafikone, slajdove, slike, video, stil odgovora agenata te alate koji mjere šablonski sadržaj umjetne inteligencije ili štite od njega.

## Katalog

Svako područje ima vlastitu stranicu na engleskom, sa svim stavkama, opisom onoga što svaki projekt radi i našom prosudbom. Prosudba može biti kritična, a poznati projekti nalaze se na popisu čak i tada.

- [Tekstovi](../index/writing.md)
- [Dokumentacija](../index/docs.md)
- [Kod](../index/code.md)
- [Dizajn sučelja](../index/design.md)
- [UI kompleti i dizajnerski sustavi](../index/ui-kits.md)
- [Objava i lansiranje](../index/shipping.md)
- [Grafikoni i dijagrami](../index/dataviz.md)
- [Slajdovi](../index/slides.md)
- [Slike](../index/images.md)
- [Video i animacija](../index/video.md)
- [Stil odgovora agenta](../index/chat-style.md)
- [Mjerenje](../index/measurement.md)
- [Zaštita](../index/defences.md)

[Pregled kataloga](../index/README.md) objašnjava kako čitati stavku i kako se stavke biraju.

## Kako koristiti vještine

Vještine su napisane na engleskom. Agent ih može slijediti dok piše na bilo kojem jeziku.

| Vještina | Koristite je kada |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | pišete ili uređujete tekst koji će ljudi čitati |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | pišete, uređujete ili pregledavate kod |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | pišete ili pregledavate dokumentaciju za razvojne programere |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | dizajnirate ili izrađujete web-stranicu, zaslon aplikacije ili komponentu |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | izrađujete aplikaciju kojom će se služiti stvarni korisnici ili odlučujete je li spremna |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | izrađujete ili pregledavate grafikon ili dijagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | pišete ili izrađujete prezentaciju |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | odgovarate u razgovoru ili u sesiji s agentom |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | pišete upit za model koji generira slike, crtate sliku pomoću koda ili pregledavate generiranu sliku |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | izrađujete video ili animirani film, pomoću koda ili upitom modelu koji generira video |

Svaka je vještina jedna Markdown datoteka kraća od 800 riječi, a njezini su izvori navedeni uz nju. Vještine stavljaju postupak ispred zabrana: sam popis zabranjenih obrazaca samo je gurao model prema sljedećoj zadanoj navici, pa svaka vještina počinje onim što treba učiniti i završava zaštitom od pretjeranog ispravljanja.

U alatu Claude Code instalirajte ih sve kao dodatak:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

U bilo kojem drugom agentu zalijepite glavni dio datoteke `SKILL.md` u datoteku s pravilima koju vaš agent čita i zadržite redak o autorstvu na kraju.

Vještina je tekst koji će agent poslušati, zato je pročitajte prije instalacije, uključujući i naše. Naše ne sadrže naredbe ni poveznice izvan ovog repozitorija.

## Ocjenjivanje rada

```bash
python3 scorer/slop_score.py draft.md
```

Skripti za ocjenjivanje potreban je Python 3.9 ili noviji i ništa drugo. Broji samo površinske obrasce: niska ocjena ne znači da je rad dobar, a nijedna ocjena ne govori tko je napisao tekst. Ima pravila o odabiru riječi i izraza za engleski, španjolski i još 31 jezik. Tekst na bilo kojem drugom jeziku prolazi samo provjere koje vrijede za sve jezike, poput provjere emojija u ulozi naslova. Za pravila novog jezika potrebna su dva izvora napisana na tom jeziku, a pomoći oko njih možete u [ovoj raspravi](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Radi li?

Svaku smo vještinu isprobali na modelu Claude Sonnet: svaki smo upit po tri puta pokrenuli s vještinom i bez nje i objavili sve odgovore. Niža ocjena pokazuje da je model slijedio vještinu. Ne pokazuje da čitatelji više vole rezultat, a slijepa usporedba koju bi proveli ljudi još nije napravljena. Čitanje odgovora naučilo nas je više od ocjena: bez vještine za pisanje model je izmišljao činjenice kad god ih upit nije davao, a s njom je ostavljao vidljive praznine koje treba popuniti. [Stranica s testovima](../evals/README.md), na engleskom, donosi rezultate i njihova ograničenja.

## Zašto katalog, a ne jedan veliki zbir pravila

Dugi skupovi pravila slabije se poštuju i skuplji su. Izvori proturječe jedni drugima, velik dio su kopije, a licencije se razlikuju. Zato projekt upućuje na izvore uz prosudbu o svakome, za svako područje izvodi po jednu kratku vještinu iz pravila oko kojih se slaže više neovisnih izvora i mjeri što vještine mijenjaju.

Izvore su čitali agenti Claude prema uputama održavatelja i ništa nisu klonirali ni pokretali. [Bilješke s čitanja](../research/) objavljene su, a netočna prosudba je pogreška koju možete prijaviti.

## Doprinos

Doprinosi su dobrodošli na engleskom, a [CONTRIBUTING.md](../CONTRIBUTING.md) objašnjava kako. Ispravci ovog prijevoda dobrodošli su na hrvatskom.

## Licencija i navođenje autora

Sadržaj je objavljen pod licencijom [CC BY 4.0](../LICENSE), a kod pod licencijom [Apache 2.0](../LICENSE-CODE). Obje zahtijevaju navođenje autora. Ako kopirate, prevodite ili prilagođavate bilo što odavde, prikažite ovaj redak o autorstvu ondje gdje će ga vaši čitatelji vidjeti, na engleskom i točno kako je napisan:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repozitoriji u katalogu pripadaju svojim autorima i zadržavaju vlastite licencije.
