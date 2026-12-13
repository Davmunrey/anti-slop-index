<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, model umetne inteligence, je to stran prevedel iz [angleškega README-ja](../README.md), noben materni govorec pa je še ni pregledal. Merodajna je angleška različica. Če znate slovensko, lahko [popravite prevod](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Pregled zahtev za združitev](../examples/pr-review/) · [Preizkusite interaktivni prikaz](https://davmunrey.github.io/anti-slop-index/#playground) · [Ponovite primer ali dodajte svojega](../examples/maintenance/#replay-a-business-rule)

Skrbno izbran indeks repozitorijev, ki vam pomagajo, da se izognete šablonski vsebini umetne inteligence, nabor kratkih veščin, izpeljanih iz njih, in ocenjevalnik, ki pokaže, ali sploh kaj od tega deluje.

Zajema pisanje, dokumentacijo, kodo, oblikovanje vmesnikov, komplete uporabniških vmesnikov, s katerimi gradijo agenti, izdajo aplikacije, grafikone, prosojnice, slike, video, slog odgovorov agentov ter orodja, ki merijo množično ustvarjeno šablonsko vsebino umetne inteligence ali pred njo varujejo.

## Indeks

Vsako področje ima svojo stran v angleščini, kjer so navedeni vsi vnosi, kaj kateri počne in naša ocena vsakega. Ocena je lahko kritična in tudi takrat znane projekte uvrstimo na seznam.

- [Pisanje](../index/writing.md)
- [Dokumentacija](../index/docs.md)
- [Koda](../index/code.md)
- [Oblikovanje vmesnikov](../index/design.md)
- [Kompleti uporabniških vmesnikov in oblikovalski sistemi](../index/ui-kits.md)
- [Izdaja in lansiranje](../index/shipping.md)
- [Grafikoni in diagrami](../index/dataviz.md)
- [Prosojnice](../index/slides.md)
- [Slike](../index/images.md)
- [Video in animacija](../index/video.md)
- [Slog odgovorov agentov](../index/chat-style.md)
- [Merjenje](../index/measurement.md)
- [Obramba](../index/defences.md)

[Pregled indeksa](../index/README.md) pojasni, kako brati vnos in kako vnose izbiramo.

## Uporaba veščin

Veščine so napisane v angleščini. Agent jim lahko sledi ne glede na to, v katerem jeziku piše.

| Veščina | Uporabite jo, ko |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | pišete ali urejate besedilo, ki ga bodo brali ljudje |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | pišete, urejate ali pregledujete kodo |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | pišete ali pregledujete dokumentacijo za razvijalce |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | oblikujete ali gradite spletno stran, zaslon aplikacije ali komponento |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | gradite aplikacijo, do katere bodo prišli resnični uporabniki, ali se odločate, ali je pripravljena |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | izdelujete ali pregledujete grafikon ali diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | pišete ali sestavljate predstavitev s prosojnicami |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | odgovarjate v klepetu ali v seji z agentom |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | pišete poziv za model za generiranje slik, rišete sliko s kodo ali pregledujete generirano sliko |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | izdelujete video ali animirani film, bodisi s kodo bodisi s pozivom modelu za generiranje videa |

Vsaka veščina je ena datoteka Markdown z manj kot 800 besedami, viri pa so navedeni ob njej. Veščine dajejo postopku prednost pred prepovedmi: sam seznam prepovedanih vzorcev je model le premaknil k naslednji privzeti navadi, zato se vsaka veščina začne s tem, kaj storiti, in konča z varovalkami proti padcu v drugo skrajnost.

V Claude Code jih namestite vse hkrati kot vtičnik:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

V katerem koli drugem agentu prilepite vsebino datoteke `SKILL.md` v datoteko s pravili, ki jo bere vaš agent, in na koncu ohranite vrstico z navedbo avtorstva.

Veščina je besedilo, ki ga bo agent ubogal, zato jo pred namestitvijo preberite, tudi če je naša. Naše ne vsebujejo ne ukazov ne povezav, ki bi vodile zunaj tega repozitorija.

## Ocenite svoje delo

```bash
python3 scorer/slop_score.py draft.md
```

Ocenjevalnik potrebuje samo Python 3.9 ali novejši, nič drugega. Šteje le površinske vzorce: nizka ocena ne pomeni, da je delo dobro, in nobena ocena ne pove, kdo je besedilo napisal. Ima pravila o izbiri besed in izrazov za angleščino, španščino in še 31 drug jezik. Za besedila v drugih jezikih veljajo le preverjanja, ki delujejo v vseh jezikih, na primer emodžiji, uporabljeni kot naslovi. Pravila za nov jezik potrebujejo dva vira, napisana v tem jeziku, pri njih pa lahko pomagate v [tem zahtevku](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Ali deluje?

Vsako veščino smo preizkusili na modelu Claude Sonnet z njo in brez nje, po trikrat za vsak poziv, in objavili vse odgovore. Nižja ocena pokaže, da je model veščini sledil. Ne pokaže pa, da je bralcem rezultat ljubši, in slepe primerjave, v kateri bi presojali ljudje, še ni bilo. Branje odgovorov nas je naučilo več kot ocene: brez veščine za pisanje si je model izmišljal dejstva, kadar jih poziv ni navedel, z njo pa je puščal vidne vrzeli za dopolnitev. [Stran z evalvacijami](../evals/README.md), v angleščini, predstavi rezultate in njihove omejitve.

## Zakaj indeks in ne ena velika združena zbirka?

Dolgi nabori pravil se manj dosledno upoštevajo in so dražji. Viri si nasprotujejo, veliko je kopij, licence pa se razlikujejo. Zato projekt navaja povezave do virov z oceno vsakega, za vsako področje izpelje eno kratko veščino iz pravil, o katerih se strinja več neodvisnih virov, in meri, kaj veščine spremenijo.

Vire so prebrali agenti Claude pod vodstvom vzdrževalca projekta in ničesar niso ne klonirali ne zagnali. [Zapiski z branja](../research/) so objavljeni, napačno oceno pa lahko prijavite kot napako.

## Sodelovanje

Prispevki so dobrodošli v angleščini, [CONTRIBUTING.md](../CONTRIBUTING.md) pa pojasni, kako. Popravki tega prevoda so dobrodošli v slovenščini.

## Licenca in navedba avtorstva

Vsebina je na voljo pod licenco [CC BY 4.0](../LICENSE), koda pa pod licenco [Apache 2.0](../LICENSE-CODE). Obe zahtevata navedbo avtorstva. Če karkoli od tu kopirate, prevedete ali priredite, to vrstico z navedbo avtorstva objavite tam, kjer jo bodo videli vaši bralci, v angleščini in točno tako, kot je zapisana:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repozitoriji v indeksu pripadajo svojim avtorjem in ohranijo svoje licence.
