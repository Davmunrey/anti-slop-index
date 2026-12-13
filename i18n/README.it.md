<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, un modello di IA, ha tradotto questa pagina dal [README in inglese](../README.md) e nessun madrelingua l'ha ancora rivista. Fa fede la versione inglese. Se conosci l'italiano, puoi [correggere la traduzione](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Esaminare le pull request](../examples/pr-review/) · [Provare la demo interattiva](https://davmunrey.github.io/anti-slop-index/#playground) · [Riprodurre il caso o proporne uno](../examples/maintenance/#replay-a-business-rule)

Un indice ragionato dei repository che aiutano a evitare i contenuti generici prodotti dall'IA, una serie di skill brevi distillate da questi e uno strumento di punteggio che indica se qualcosa di tutto ciò funziona.

Copre la scrittura, la documentazione, il codice, il design delle interfacce, i kit UI con cui costruiscono gli agenti, il rilascio di un'app, i grafici, le slide, le immagini, i video, lo stile delle risposte degli agenti e gli strumenti che misurano questi contenuti generici o proteggono da essi.

## L'indice

Ogni area ha una pagina dedicata, in inglese, con tutte le voci, che cosa fa ciascuna e il nostro verdetto. Un verdetto può essere critico, e i progetti noti compaiono nell'elenco anche quando lo è.

- [Scrittura](../index/writing.md)
- [Documentazione](../index/docs.md)
- [Codice](../index/code.md)
- [Design delle interfacce](../index/design.md)
- [Kit UI e design system](../index/ui-kits.md)
- [Rilascio e lancio](../index/shipping.md)
- [Grafici e diagrammi](../index/dataviz.md)
- [Slide](../index/slides.md)
- [Immagini](../index/images.md)
- [Video e animazione](../index/video.md)
- [Stile delle risposte degli agenti](../index/chat-style.md)
- [Misurazione](../index/measurement.md)
- [Difese](../index/defences.md)

La [panoramica dell'indice](../index/README.md) spiega come si legge una voce e come si scelgono le voci.

## Usare le skill

Le skill sono scritte in inglese. Un agente può seguirle qualunque sia la lingua in cui scrive.

| Skill | Usala quando |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | scrivi o modifichi testi che verranno letti da persone |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | scrivi, modifichi o revisioni codice |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | scrivi o rivedi la documentazione per sviluppatori |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | progetti o realizzi una pagina web, una schermata di un'app o un componente |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | sviluppi un'app che arriverà a utenti reali, o decidi se è pronta |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | crei o revisioni un grafico o un diagramma |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | scrivi o prepari una presentazione |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | rispondi in una chat o in una sessione con un agente |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | scrivi un prompt per un modello che genera immagini, disegni un'immagine con il codice o revisioni un'immagine generata |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | realizzi un video o un film d'animazione, con il codice o con un prompt per un modello che genera video |

Ogni skill è un unico file Markdown di meno di 800 parole, con le fonti citate accanto. Le skill mettono il metodo prima del divieto: un elenco di schemi vietati, da solo, spingeva il modello verso il suo automatismo successivo, quindi ogni skill comincia da cosa fare e finisce con delle salvaguardie contro la correzione eccessiva.

In Claude Code, installale tutte come plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

In qualsiasi altro agente, incolla il corpo di un `SKILL.md` nel file di regole che legge il tuo agente e conserva la riga di attribuzione alla fine.

Un agente obbedirà al testo di una skill, quindi leggi ogni skill prima di installarla, comprese le nostre. Le nostre non contengono comandi né link al di fuori di questo repository.

## Dare un punteggio al tuo lavoro

```bash
python3 scorer/slop_score.py draft.md
```

Lo strumento di punteggio richiede Python 3.9 o successivo e nient'altro. Conta solo schemi superficiali: un punteggio basso non significa che il lavoro sia buono, e nessun punteggio dice chi ha scritto un testo. Ha regole di formulazione per l'inglese, lo spagnolo e altre 31 lingue. I testi in qualsiasi altra lingua ricevono soltanto i controlli validi in tutte le lingue, come le emoji usate come titoli. Le regole per una nuova lingua richiedono due fonti scritte in quella lingua, e puoi dare una mano in [questa issue](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Funziona?

Abbiamo messo alla prova ogni skill su Claude Sonnet, con e senza di essa, tre volte per prompt, e abbiamo pubblicato tutte le risposte. Un punteggio più basso mostra che il modello ha seguito la skill. Non mostra che i lettori preferiscano il risultato, e non è ancora stato fatto nessun confronto alla cieca con delle persone. Leggere le risposte ha insegnato più dei punteggi: senza la skill di scrittura, il modello inventava fatti ogni volta che un prompt non ne forniva, e con la skill lasciava lacune visibili da colmare. La [pagina delle valutazioni](../evals/README.md), in inglese, riporta i risultati e i loro limiti.

## Perché un indice e non una grande fusione

Gli insiemi di regole lunghi vengono seguiti con meno precisione e costano di più. Le fonti si contraddicono a vicenda, buona parte del materiale è copiato e le licenze sono diverse. Per questo il progetto rimanda alle fonti con un verdetto su ciascuna, distilla una skill breve per area dalle regole su cui concordano più fonti indipendenti e misura che cosa cambiano le skill.

La lettura l'hanno fatta agenti Claude, sotto la guida del responsabile del progetto, senza clonare né eseguire nulla. Le [note di lettura](../research/) sono pubblicate, e un verdetto sbagliato è un bug che puoi segnalare.

## Contribuire

I contributi sono benvenuti in inglese, e [CONTRIBUTING.md](../CONTRIBUTING.md) spiega come fare. Le correzioni a questa traduzione sono benvenute in italiano.

## Licenza e attribuzione

I contenuti sono distribuiti con licenza [CC BY 4.0](../LICENSE) e il codice con licenza [Apache 2.0](../LICENSE-CODE). Entrambe richiedono l'attribuzione. Se copi, traduci o adatti qualcosa di questo progetto, mostra questa riga di attribuzione dove i tuoi lettori possano vederla, in inglese e così com'è scritta:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

I repository dell'indice appartengono ai rispettivi autori e mantengono le proprie licenze.
