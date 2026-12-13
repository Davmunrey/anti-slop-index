<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, un model de IA, a tradus această pagină din [README-ul în engleză](../README.md), iar niciun vorbitor nativ nu a verificat-o încă. Versiunea de referință este cea în engleză. Dacă știți limba română, puteți [corecta traducerea](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Verificarea cererilor de integrare](../examples/pr-review/) · [Încercați demonstrația interactivă](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproduceți exemplul sau adăugați unul propriu](../examples/maintenance/#replay-a-business-rule)

Un index alcătuit cu grijă al depozitelor care vă ajută să evitați conținutul generic produs de IA, un set de abilități scurte extrase din ele și un script de punctare care vă arată dacă ceva din toate acestea chiar funcționează.

Acoperă scrierea, documentația, codul, designul de interfață, kiturile UI cu care lucrează agenții, livrarea unei aplicații, graficele, prezentările, imaginile, materialele video, stilul răspunsurilor date de agenți și instrumentele care măsoară conținutul generic fabricat în serie de IA sau care protejează împotriva lui.

## Indexul

Fiecare domeniu are pagina lui, în engleză, cu toate intrările, ce face fiecare și verdictul nostru despre ea. Verdictul poate fi critic, iar proiectele cunoscute sunt incluse chiar și atunci.

- [Scriere](../index/writing.md)
- [Documentație](../index/docs.md)
- [Cod](../index/code.md)
- [Design de interfață](../index/design.md)
- [Kituri UI și sisteme de design](../index/ui-kits.md)
- [Livrare și lansare](../index/shipping.md)
- [Grafice și diagrame](../index/dataviz.md)
- [Prezentări](../index/slides.md)
- [Imagini](../index/images.md)
- [Video și animație](../index/video.md)
- [Stilul răspunsurilor agenților](../index/chat-style.md)
- [Măsurare](../index/measurement.md)
- [Apărare](../index/defences.md)

[Prezentarea generală a indexului](../index/README.md) explică cum se citește o intrare și cum sunt alese intrările.

## Folosirea abilităților

Abilitățile sunt scrise în engleză. Un agent le poate urma indiferent de limba în care scrie.

| Abilitate | Folosiți-o când |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | scrieți sau editați texte pe care le vor citi oameni |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | scrieți, modificați sau revizuiți cod |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | scrieți sau revizuiți documentația pentru dezvoltatori |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | proiectați sau construiți o pagină web, un ecran de aplicație ori o componentă |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | construiți o aplicație la care vor ajunge utilizatori reali sau decideți dacă este gata |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | creați sau verificați un grafic ori o diagramă |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | scrieți sau construiți o prezentare |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | răspundeți într-un chat sau într-o sesiune cu un agent |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | scrieți un prompt pentru un model care generează imagini, desenați o imagine folosind cod sau verificați o imagine generată |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | realizați un videoclip sau un film de animație, fie folosind cod, fie printr-un prompt pentru un model care generează video |

Fiecare abilitate este un singur fișier Markdown cu mai puțin de 800 de cuvinte, cu sursele menționate alături. Abilitățile pun procesul înaintea interdicțiilor: o simplă listă de tipare interzise împingea modelul spre următorul lui obicei implicit, așa că fiecare abilitate începe cu ce trebuie făcut și se încheie cu protecții împotriva căderii în extrema cealaltă.

În Claude Code, instalați-le pe toate ca plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

În orice alt agent, lipiți conținutul unui fișier `SKILL.md` în fișierul de reguli pe care îl citește agentul dumneavoastră și păstrați la final rândul de atribuire.

O abilitate este un text pe care agentul îl va asculta, așa că citiți-o înainte s-o instalați, chiar dacă e una de-a noastră. Ale noastre nu conțin comenzi și nici linkuri în afara acestui depozit.

## Evaluați-vă munca

```bash
python3 scorer/slop_score.py draft.md
```

Scriptul de punctare are nevoie doar de Python 3.9 sau de o versiune mai nouă. Numără numai tipare de suprafață: un scor mic nu înseamnă că lucrarea e bună, iar niciun scor nu spune cine a scris un text. Are reguli de formulare pentru engleză, spaniolă și alte 31 de limbi. Textele în orice altă limbă trec doar prin verificările valabile în toate limbile, cum ar fi emoji folosite ca titluri. Regulile pentru o limbă nouă au nevoie de două surse scrise în acea limbă, iar la ele puteți ajuta în [acest tichet](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funcționează?

Am testat fiecare abilitate pe Claude Sonnet, cu ea și fără ea, de trei ori pentru fiecare prompt, și am publicat toate răspunsurile. Un scor mai mic arată că modelul a urmat abilitatea. Nu arată că cititorii preferă rezultatul, iar nicio comparație oarbă cu evaluatori umani nu a fost făcută încă. Lectura răspunsurilor ne-a învățat mai mult decât scorurile: fără abilitatea dedicată scrisului, modelul inventa fapte ori de câte ori un prompt nu le oferea, iar cu ea lăsa goluri vizibile, de completat. [Pagina de evaluări](../evals/README.md), în engleză, prezintă rezultatele și limitele lor.

## De ce un index și nu o singură compilație mare?

Seturile lungi de reguli sunt respectate mai puțin riguros și costă mai mult. Sursele se contrazic, multe dintre ele sunt copii, iar licențele diferă. De aceea, proiectul trimite la surse, cu un verdict pentru fiecare, distilează câte o abilitate scurtă pe domeniu din regulile asupra cărora cad de acord mai multe surse independente și măsoară ce schimbă abilitățile.

Lectura au făcut-o agenți Claude, sub îndrumarea responsabilului proiectului, fără să cloneze sau să ruleze ceva. [Notițele de lectură](../research/) sunt publice, iar un verdict greșit este o eroare pe care o puteți raporta.

## Contribuții

Contribuțiile sunt binevenite în engleză, iar [CONTRIBUTING.md](../CONTRIBUTING.md) explică cum. Corecturile la această traducere sunt binevenite în română.

## Licență și atribuire

Conținutul este licențiat sub [CC BY 4.0](../LICENSE), iar codul sub [Apache 2.0](../LICENSE-CODE). Ambele cer atribuire. Dacă copiați, traduceți sau adaptați ceva de aici, afișați acest rând de atribuire acolo unde îl vor vedea cititorii dumneavoastră, în engleză, exact așa cum este scris:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Depozitele din index aparțin autorilor lor și își păstrează propriile licențe.
