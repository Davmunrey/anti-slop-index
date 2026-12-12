# Catalan wording checks

Reviewed 2026-12-12. [The six rules](../scorer/rules/writing-ca.json) cover translation choices in Catalan and wordy administrative prose. The evidence supports editorial suggestions. These sources do not measure how often a model uses the phrases.

## What the sources support

[Llepafils](https://github.com/00spoiler00/llepafils/blob/main/server/src/ia-rules.js) identifies the first four patterns in its Catalan checker. We checked each against a separate Catalan guide and narrowed the matching context.

| Rule | Independent evidence and scope |
|---|---|
| CA001 | [Optimot, fitxa 7418/4](https://aplicacions.llengua.gencat.cat/llc/AppJava/index.html?action=Principal&categories_avansada=&clickLink=detall&database=FITXES_PUB&databaseFilter=FITXES_PUB&databaseFilterName=Fitxes+de+l%27Optimot&databases_avansada=&idFont=14810&idHit=14810&input_cercar=article+i+dia+de+la+setmana&method=detall&numPagina=3&numeroResultat=27&parameterField=FITXES_PUB&parameterFilter=Sintaxi&tematica=&tipusCerca=cerca.tot&tipusFont=Fitxes+de+l%27Optimot&titol=Com+es+diu+%3Cem%3Ea+d%C3%ADa+de+hoy%3C%2Fem%3E+en+catal%C3%A0%3F) suggests shorter expressions for present time. The rule leaves the everyday expression *dia a dia* alone. |
| CA002 | [UPC, Observacions sobre lèxic](https://www.upc.edu/slt/ca/redaccio-i-comunicacio/recursos-redaccio/dubtes-frequents/lexic) distinguishes applying for something from applying a rule. The check requires a form of *voler*, an infinitive and a position or grant. |
| CA003 | [Softcatalà, Guia d’estil, Apèndixs](https://www.softcatala.org/guia-estil-de-softcatala/apendixs/) gives the computing term for *library*. We require a programming language after the noun to spare bookshops. |
| CA004 | [TERMCAT](https://termcat.cat/ca/actualitat/apunts/com-podem-traduir-la-forma-anglesa-support-informatica) and Softcatalà both discuss software compatibility. Only named file formats count. |
| CA005 | [Universitat de Barcelona, criterion 3554](https://www.ub.edu/llibre-estil/criteri.php?id=3554), [Institut d’Estudis Catalans, §6.74](https://criteria.iec.cat/wp-content/uploads/2015/11/7-1-2_Llibre-d-estil-de-les-PAU-4a-ed-2015.pdf#page=74) and [UPC, Lèxic simple](https://www.upc.edu/slt/ca/redaccio-i-comunicacio/recursos-redaccio/criteris-linguistics/frases-lexic-paragraf/lexic-simple) discuss figurative levels. Four frames followed by a comma keep the rule clear of physical heights and most grades. |
| CA006 | UPC’s *Lèxic simple* and the [Generalitat’s Manual d’elaboració de normes, p. 75](https://portaljuridic.gencat.cat/web/.content/02_-_actualitat/imatges/manual-elaboracio-normes-2024.pdf#page=75) recommend a direct verb when it expresses the action. The rule covers reading, awarding and checking. |

We left out *cal destacar*, openers about the modern world and long dashes. The earlier search found only one original Catalan list for those candidates. Adaptations of the same English list add no independent evidence.

## Review on older prose

The [Catalan AnCora test split](https://github.com/UniversalDependencies/UD_Catalan-AnCora/blob/r2.9/ca_ancora-ud-test.conllu) in Universal Dependencies 2.9 dates to November 2021. We took only the `# text = ` fields, joined sentences with a newline and wrote one temporary text file for each `# newdoc id = ` marker. The corpus stays upstream.

Running `python3 scripts/false_positives.py FOLDER --domain writing-ca --examples 100` on all 187 news articles (1,846 sentences, 49,522 words) returned zero matches for each rule. There were no hits to inspect. News provides little coverage of programming manuals or application forms. The positive and near-miss cases in the rule file exercise those contexts separately.

## Choosing a language

Before this change the scorer sent 49 of 171 eligible Catalan articles to Spanish. Extra function words such as *dels*, *pels* and *perquè* help separate the two. The list also includes *va* and *van*, common in Catalan past tense forms. We left *es*, *del*, *al* and *en* out of the Catalan list.

We compared automatic routing before and after the edit on the same 2.9 test splits. Only samples meeting the existing 50-word threshold enter the table. The first three splits have document markers. For Italian and French we grouped consecutive sentences in sets of ten and kept the last group if long enough.

| Expected language | Eligible samples | Correct before | Correct after |
|---|---:|---:|---:|
| [Catalan](https://github.com/UniversalDependencies/UD_Catalan-AnCora/tree/r2.9) | 171 | 122 | 167 |
| [Spanish](https://github.com/UniversalDependencies/UD_Spanish-AnCora/tree/r2.9) | 152 | 152 | 152 |
| [Portuguese](https://github.com/UniversalDependencies/UD_Portuguese-Bosque/tree/r2.9) | 191 | 190 | 190 |
| [Italian](https://github.com/UniversalDependencies/UD_Italian-ISDT/tree/r2.9) | 48 | 48 | 48 |
| [French](https://github.com/UniversalDependencies/UD_French-GSD/tree/r2.9) | 42 | 42 | 42 |

These are development checks. We used the Catalan sample while picking the words. Four Catalan articles still route to Spanish. The controls retained all their previous labels, including one Portuguese sample assigned to Spanish. For short texts or a wrong guess, select `writing-ca` explicitly.

### Corpus credits

- Taulé, M., M. A. Martí and M. Recasens (2008). *AnCora: Multilevel Annotated Corpora for Catalan and Spanish*. Sixth International Conference on Language Resources and Evaluation, Marrakesh.
- Rademaker, A. et al. (2017). [Universal Dependencies for Portuguese](https://aclanthology.org/W17-6523/). Depling.
- Bosco, C. et al. (2014). Italian Stanford Dependency Treebank, EVALITA.
- Guillaume, B., M.-C. de Marneffe and G. Perrier (2019). [Conversion et améliorations de corpus du français annotés en Universal Dependencies](https://hal.inria.fr/hal-02267418). TAL 60(2).
- McDonald, R. et al. (2013). *Universal Dependency Annotation for Multilingual Parsing*. ACL. [French GSD acknowledgments](https://github.com/UniversalDependencies/UD_French-GSD/blob/r2.9/README.md).
