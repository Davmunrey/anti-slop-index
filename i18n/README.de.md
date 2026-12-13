<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, ein KI-Modell, hat diese Seite aus der [englischen README](../README.md) übersetzt, und bisher hat niemand mit Deutsch als Muttersprache sie geprüft. Maßgeblich ist die englische Fassung. Wenn Sie Deutsch lesen, können Sie [die Übersetzung korrigieren](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Pull Requests prüfen](../examples/pr-review/) · [Interaktive Demo ausprobieren](https://davmunrey.github.io/anti-slop-index/#playground) · [Beispiel nachstellen oder eigenes beitragen](../examples/maintenance/#replay-a-business-rule)

Ein kuratierter Index der Repositorys, die Ihnen helfen, austauschbare KI-Ergebnisse zu vermeiden, dazu eine Reihe kurzer Skills, die aus ihnen destilliert sind, und ein Bewertungsskript, das zeigt, ob davon überhaupt etwas wirkt.

Er umfasst Texte, Dokumentation, Code, Interface-Design, die UI-Kits, mit denen Agenten bauen, die Veröffentlichung einer App, Diagramme, Folien, Bilder, Video, den Antwortstil von Agenten sowie Werkzeuge, die KI-Einheitsbrei messen oder davor schützen.

## Der Index

Jeder Bereich hat eine eigene Seite auf Englisch mit allen Einträgen, ihrer Funktion und unserem Urteil dazu. Ein Urteil kann kritisch ausfallen, und bekannte Projekte stehen auch dann im Index.

- [Texte](../index/writing.md)
- [Dokumentation](../index/docs.md)
- [Code](../index/code.md)
- [Interface-Design](../index/design.md)
- [UI-Kits und Designsysteme](../index/ui-kits.md)
- [Veröffentlichung und Launch](../index/shipping.md)
- [Diagramme und Schaubilder](../index/dataviz.md)
- [Folien](../index/slides.md)
- [Bilder](../index/images.md)
- [Video und Animation](../index/video.md)
- [Antwortstil von Agenten](../index/chat-style.md)
- [Messung](../index/measurement.md)
- [Schutzmaßnahmen](../index/defences.md)

Die [Übersicht zum Index](../index/README.md) erklärt, wie man einen Eintrag liest und wie Einträge ausgewählt werden.

## Die Skills nutzen

Die Skills sind auf Englisch geschrieben. Ein Agent kann sie befolgen, egal in welcher Sprache er schreibt.

| Skill | Verwenden, wenn Sie |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | Fließtext für menschliche Leser schreiben oder überarbeiten |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | Code schreiben, überarbeiten oder prüfen |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | Dokumentation für Entwickler schreiben oder prüfen |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | eine Webseite, einen App-Bildschirm oder eine Komponente entwerfen oder bauen |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | eine App bauen, die echte Nutzer erreichen wird, oder entscheiden, ob sie so weit ist |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | ein Diagramm oder Schaubild erstellen oder prüfen |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | einen Foliensatz schreiben oder erstellen |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | in einem Chat oder einer Agentensitzung antworten |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | einen Prompt für ein Bildmodell schreiben, ein Bild mit Code zeichnen oder ein generiertes Bild prüfen |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | ein Video oder einen Animationsfilm erstellen, mit Code oder per Prompt an ein Videomodell |

Jeder Skill ist eine einzelne Markdown-Datei mit weniger als 800 Wörtern, und seine Quellen sind gleich daneben genannt. Die Skills stellen das Vorgehen vor das Verbot: Eine Liste verbotener Muster allein ließ das Modell nur auf seine nächste Gewohnheit ausweichen, deshalb beginnt jeder Skill mit dem, was zu tun ist, und endet mit Schutzregeln gegen Überkorrektur.

In Claude Code installieren Sie alle zusammen als Plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

In jedem anderen Agenten fügen Sie den Text einer `SKILL.md` in die Regeldatei ein, die Ihr Agent liest, und lassen die Zeile mit der Quellenangabe am Ende stehen.

Ein Skill ist Text, dem ein Agent gehorcht. Lesen Sie deshalb jeden Skill, bevor Sie ihn installieren, unsere eingeschlossen. Unsere enthalten keine Befehle und keine Links außerhalb dieses Repositorys.

## Die eigene Arbeit bewerten

```bash
python3 scorer/slop_score.py draft.md
```

Das Bewertungsskript braucht Python 3.9 oder neuer und sonst nichts. Es zählt nur Muster an der Oberfläche: Eine niedrige Punktzahl heißt nicht, dass die Arbeit gut ist, und keine Punktzahl verrät, wer einen Text geschrieben hat. Es kennt Formulierungsregeln für Englisch, Spanisch und 31 weitere Sprachen. Texte in anderen Sprachen durchlaufen nur die Prüfungen, die in jeder Sprache gelten, etwa Emojis als Überschriften. Regeln für eine neue Sprache brauchen zwei Quellen, die in dieser Sprache geschrieben sind, und Sie können in [diesem Issue](https://github.com/Davmunrey/anti-slop-index/issues/11) dabei helfen.

## Wirkt es?

Wir haben jeden Skill auf Claude Sonnet getestet, jeweils mit und ohne Skill, dreimal pro Prompt, und jede Antwort veröffentlicht. Eine niedrigere Punktzahl zeigt, dass das Modell dem Skill gefolgt ist. Sie zeigt nicht, dass Leser das Ergebnis vorziehen, und einen Blindvergleich durch Menschen gibt es noch nicht. Aus den Antworten haben wir mehr gelernt als aus den Punktzahlen: Ohne den Schreib-Skill erfand das Modell Fakten, sobald ein Prompt keine lieferte, und mit ihm ließ es sichtbare Lücken zum Ausfüllen offen. Die englischsprachige [Seite zu den Evaluationen](../evals/README.md) nennt die Ergebnisse und ihre Grenzen.

## Warum ein Index statt einer großen Zusammenführung

Lange Regelwerke werden weniger genau befolgt und kosten mehr. Die Quellen widersprechen einander, vieles davon ist kopiert, und die Lizenzen unterscheiden sich. Deshalb verlinkt das Projekt die Quellen mit einem Urteil zu jeder einzelnen, destilliert pro Bereich einen kurzen Skill aus den Regeln, in denen sich mehrere unabhängige Quellen einig sind, und misst, was die Skills verändern.

Die Lektüre haben Claude-Agenten unter Anleitung des Maintainers übernommen, und sie haben nichts geklont oder ausgeführt. Die [Lesenotizen](../research/) sind veröffentlicht, und ein falsches Urteil ist ein Fehler, den Sie melden können.

## Mitwirken

Beiträge sind auf Englisch willkommen, und [CONTRIBUTING.md](../CONTRIBUTING.md) erklärt, wie das geht. Korrekturen an dieser Übersetzung sind auf Deutsch willkommen.

## Lizenz und Namensnennung

Inhalte stehen unter [CC BY 4.0](../LICENSE), Code unter [Apache 2.0](../LICENSE-CODE). Beide verlangen eine Namensnennung. Wenn Sie hier etwas kopieren, übersetzen oder bearbeiten, zeigen Sie diese Zeile dort, wo Ihre Leser sie sehen, auf Englisch und im Wortlaut:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Die Repositorys im Index gehören ihren Urhebern und behalten ihre eigenen Lizenzen.
