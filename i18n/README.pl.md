<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, model AI, przetłumaczył tę stronę z [angielskiego README](../README.md), a żaden rodzimy użytkownik polszczyzny jeszcze jej nie sprawdził. Wiążąca jest wersja angielska. Jeśli znasz polski, możesz [poprawić tłumaczenie](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Przegląd pull requestów](../examples/pr-review/) · [Wypróbuj interaktywną demonstrację](https://davmunrey.github.io/anti-slop-index/#playground) · [Odtwórz przykład lub dodaj własny](../examples/maintenance/#replay-a-business-rule)

Starannie dobrany indeks repozytoriów, które pomagają unikać sztampowych treści z AI, zestaw krótkich umiejętności opracowanych na ich podstawie i skrypt oceniający, który pokazuje, czy cokolwiek z tego działa.

Obejmuje pisanie, dokumentację, kod, projektowanie interfejsów, zestawy UI, z których korzystają agenci, wdrażanie aplikacji, wykresy, slajdy, obrazy, wideo, styl odpowiedzi agentów oraz narzędzia, które mierzą sztampowość treści generowanych przez AI albo przed nią chronią.

## Indeks

Każdy obszar ma własną stronę po angielsku, a na niej każdy wpis z opisem tego, co robi, i naszą oceną. Ocena może być krytyczna, a znane projekty trafiają na listę także wtedy, gdy wypada źle.

- [Pisanie](../index/writing.md)
- [Dokumentacja](../index/docs.md)
- [Kod](../index/code.md)
- [Projektowanie interfejsów](../index/design.md)
- [Zestawy UI i systemy projektowe](../index/ui-kits.md)
- [Wdrożenie i premiera](../index/shipping.md)
- [Wykresy i diagramy](../index/dataviz.md)
- [Slajdy](../index/slides.md)
- [Obrazy](../index/images.md)
- [Wideo i animacja](../index/video.md)
- [Styl odpowiedzi agentów](../index/chat-style.md)
- [Pomiar](../index/measurement.md)
- [Ochrona](../index/defences.md)

[Przegląd indeksu](../index/README.md) wyjaśnia, jak czytać wpisy i jak są wybierane.

## Korzystanie z umiejętności

Umiejętności są napisane po angielsku. Agent może się nimi kierować, pisząc w dowolnym języku.

| Umiejętność | Użyj jej, gdy |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | piszesz lub redagujesz tekst, który będą czytać ludzie |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | piszesz, zmieniasz lub przeglądasz kod |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | piszesz lub przeglądasz dokumentację dla programistów |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | projektujesz lub budujesz stronę internetową, ekran aplikacji albo komponent |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | budujesz aplikację, do której trafią prawdziwi użytkownicy, albo decydujesz, czy jest gotowa |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | tworzysz lub sprawdzasz wykres albo diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | piszesz lub przygotowujesz prezentację |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | odpowiadasz na czacie lub w sesji agenta |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | piszesz prompt dla modelu generującego obrazy, rysujesz obraz za pomocą kodu albo sprawdzasz wygenerowany obraz |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | tworzysz wideo lub film animowany, w kodzie albo za pomocą promptu dla modelu generującego wideo |

Każda umiejętność to jeden plik Markdown krótszy niż 800 słów, a jej źródła są wymienione obok. Umiejętności stawiają proces przed zakazami: sama lista zakazanych wzorców sprawiała, że model sięgał po kolejny domyślny nawyk, dlatego każda umiejętność zaczyna się od tego, co robić, a kończy się przestrogami przed popadaniem w drugą skrajność.

W Claude Code zainstaluj je wszystkie jako wtyczkę:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

W każdym innym agencie wklej treść pliku `SKILL.md` do pliku z regułami, który czyta twój agent, i zostaw na końcu informację o autorstwie.

Umiejętność to tekst, którego agent posłucha, więc przeczytaj każdą przed instalacją, nasze też. Nasze nie zawierają żadnych poleceń ani linków prowadzących poza to repozytorium.

## Oceń swoją pracę

```bash
python3 scorer/slop_score.py draft.md
```

Skryptowi oceniającemu wystarczy Python 3.9 lub nowszy, bez żadnych dodatków. Liczy wyłącznie wzorce powierzchniowe: niski wynik nie oznacza, że praca jest dobra, a żaden wynik nie mówi, kto napisał tekst. Ma reguły doboru słów i sformułowań dla angielskiego, hiszpańskiego i 31 innych języków. Tekst w każdym innym języku przechodzi tylko te kontrole, które działają we wszystkich językach, na przykład wykrywanie emoji użytych jako nagłówki. Reguły dla nowego języka wymagają dwóch źródeł napisanych w tym języku, a pomóc w ich przygotowaniu możesz w [tym zgłoszeniu](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Czy to działa?

Każdą umiejętność przetestowaliśmy na modelu Claude Sonnet z nią i bez niej, po trzy razy na każdy prompt, i opublikowaliśmy wszystkie odpowiedzi. Niższy wynik pokazuje, że model zastosował się do umiejętności. Nie pokazuje natomiast, że czytelnicy wolą otrzymany tekst, a ślepej próby z udziałem ludzi jeszcze nie przeprowadzono. Lektura odpowiedzi nauczyła nas więcej niż wyniki: bez umiejętności dotyczącej pisania model zmyślał fakty za każdym razem, gdy prompt ich nie podawał, a z nią zostawiał widoczne luki do uzupełnienia. [Strona z ewaluacjami](../evals/README.md), po angielsku, przedstawia wyniki i ich ograniczenia.

## Dlaczego indeks, a nie jedna wielka kompilacja?

Długie zestawy reguł są przestrzegane mniej dokładnie i więcej kosztują. Źródła sobie przeczą, wiele z nich to kopie, a licencje się różnią. Dlatego projekt odsyła do źródeł i ocenia każde z nich, dla każdego obszaru opracowuje jedną krótką umiejętność z reguł, co do których zgadza się kilka niezależnych źródeł, i mierzy, co te umiejętności zmieniają.

Źródła czytali agenci Claude pod kierunkiem opiekuna projektu i niczego nie klonowali ani nie uruchamiali. [Notatki z lektury](../research/) są publiczne, a błędną ocenę możesz zgłosić jako błąd.

## Współtworzenie

Propozycje zmian przyjmujemy po angielsku, a [CONTRIBUTING.md](../CONTRIBUTING.md) wyjaśnia, jak je zgłaszać. Poprawki do tego tłumaczenia przyjmujemy po polsku.

## Licencja i uznanie autorstwa

Treści są udostępniane na licencji [CC BY 4.0](../LICENSE), a kod na licencji [Apache 2.0](../LICENSE-CODE). Obie wymagają uznania autorstwa. Jeśli kopiujesz, tłumaczysz lub adaptujesz cokolwiek stąd, umieść poniższą informację o autorstwie tam, gdzie zobaczą ją twoi czytelnicy, po angielsku i w dokładnie takim brzmieniu:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repozytoria z indeksu należą do swoich autorów i zachowują własne licencje.
