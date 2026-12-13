<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, un modèle d'IA, a traduit cette page à partir du [README en anglais](../README.md) et aucun locuteur natif ne l'a encore relue. La version anglaise fait foi. Si vous lisez le français, vous pouvez [corriger la traduction](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Examiner les pull requests](../examples/pr-review/) · [Essayer la démo interactive](https://davmunrey.github.io/anti-slop-index/#playground) · [Reproduire le cas ou proposer un exemple](../examples/maintenance/#replay-a-business-rule)

Un index sélectif des dépôts qui aident à éviter les contenus génériques produits par l'IA, un ensemble de compétences courtes qui en sont tirées et un outil de notation qui indique si tout cela sert à quelque chose.

Il couvre la rédaction, la documentation, le code, la conception d'interfaces, les kits d'interface avec lesquels construisent les agents, la mise en production d'une application, les graphiques, les diapositives, les images, la vidéo, le style de réponse des agents et les outils qui mesurent ces contenus génériques ou en protègent.

## L'index

Chaque domaine a sa propre page, en anglais, avec toutes les entrées, ce que fait chacune et notre verdict. Un verdict peut être critique, et les projets connus figurent dans la liste même dans ce cas.

- [Rédaction](../index/writing.md)
- [Documentation](../index/docs.md)
- [Code](../index/code.md)
- [Conception d'interfaces](../index/design.md)
- [Kits d'interface et systèmes de design](../index/ui-kits.md)
- [Mise en production et lancement](../index/shipping.md)
- [Graphiques et schémas](../index/dataviz.md)
- [Diapositives](../index/slides.md)
- [Images](../index/images.md)
- [Vidéo et animation](../index/video.md)
- [Style de réponse des agents](../index/chat-style.md)
- [Mesure](../index/measurement.md)
- [Défenses](../index/defences.md)

La [présentation de l'index](../index/README.md) explique comment lire une entrée et comment les entrées sont choisies.

## Utiliser les compétences

Les compétences sont rédigées en anglais. Un agent peut les suivre quelle que soit la langue dans laquelle il écrit.

| Compétence | À utiliser quand vous |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | écrivez ou modifiez un texte que des personnes liront |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | écrivez, modifiez ou relisez du code |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | rédigez ou relisez de la documentation pour les développeurs |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | concevez ou réalisez une page web, un écran d'application ou un composant |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | développez une application destinée à de vrais utilisateurs, ou décidez si elle est prête |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | créez ou relisez un graphique ou un schéma |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | rédigez ou montez une présentation |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | répondez dans une conversation ou une session d'agent |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | écrivez une consigne pour un modèle de génération d'images, dessinez une image avec du code ou examinez une image générée |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | réalisez une vidéo ou un film d'animation, en code ou à partir d'une consigne donnée à un modèle de génération de vidéo |

Chaque compétence tient dans un seul fichier Markdown de moins de 800 mots, avec ses sources citées à côté. Les compétences font passer la démarche avant l'interdit : une liste de motifs proscrits, à elle seule, renvoyait le modèle à son réflexe suivant, si bien que chaque compétence commence par ce qu'il faut faire et se termine par des garde-fous contre la surcorrection.

Dans Claude Code, installez-les toutes sous forme de plugin :

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Dans tout autre agent, collez le corps d'un `SKILL.md` dans le fichier de règles que lit votre agent et conservez la ligne d'attribution à la fin.

Une compétence est un texte auquel un agent va obéir : lisez donc chacune avant de l'installer, les nôtres comprises. Les nôtres ne contiennent ni commande ni lien extérieur à ce dépôt.

## Noter votre travail

```bash
python3 scorer/slop_score.py draft.md
```

L'outil de notation requiert Python 3.9 ou une version plus récente, et rien d'autre. Il ne compte que des motifs de surface : une note basse ne veut pas dire que le travail soit bon, et aucune note ne dit qui a écrit un texte. Il comporte des règles de formulation pour l'anglais, l'espagnol et 31 autres langues. Un texte dans toute autre langue ne passe que les vérifications valables dans toutes les langues, comme les émojis utilisés en guise de titres. Les règles d'une nouvelle langue exigent deux sources écrites dans cette langue, et vous pouvez y contribuer dans [ce ticket](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Est-ce que cela fonctionne ?

Nous avons testé chaque compétence sur Claude Sonnet, avec et sans elle, trois fois par consigne, et publié toutes les réponses. Une note plus basse montre que le modèle a suivi la compétence. Elle ne montre pas que les lecteurs préfèrent le résultat, et aucune comparaison à l'aveugle par des personnes n'a encore été menée. La lecture des réponses a été plus instructive que les notes : sans la compétence de rédaction, le modèle inventait des faits chaque fois qu'une consigne n'en donnait pas, et avec elle, il laissait des trous visibles à combler. La [page des évaluations](../evals/README.md), en anglais, présente les résultats et leurs limites.

## Pourquoi un index plutôt qu'une grande fusion

Les longs ensembles de règles sont moins bien suivis et coûtent plus cher. Les sources se contredisent, beaucoup sont des copies et les licences diffèrent. Le projet renvoie donc aux sources avec un verdict sur chacune, tire une compétence courte par domaine des règles sur lesquelles plusieurs sources indépendantes s'accordent, et mesure ce que changent les compétences.

Des agents Claude ont fait la lecture, sous la direction du mainteneur, sans rien cloner ni exécuter. Les [notes de lecture](../research/) sont publiées, et un verdict erroné est un bug que vous pouvez signaler.

## Contribuer

Les contributions sont les bienvenues en anglais, et [CONTRIBUTING.md](../CONTRIBUTING.md) explique comment faire. Les corrections de cette traduction sont les bienvenues en français.

## Licence et attribution

Le contenu est publié sous licence [CC BY 4.0](../LICENSE) et le code sous licence [Apache 2.0](../LICENSE-CODE). Les deux licences exigent l'attribution. Si vous copiez, traduisez ou adaptez quoi que ce soit de ce projet, affichez cette ligne d'attribution là où vos lecteurs la verront, en anglais et telle qu'elle est écrite :

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Les dépôts de l'index appartiennent à leurs auteurs et conservent leurs propres licences.
