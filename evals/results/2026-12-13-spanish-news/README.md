# Spanish writing rules on news articles, 2026-12-13

The 12 [Spanish rules](../../../scorer/rules/writing-es.json) matched seven passages across 168 news articles. Five articles received a nonzero score. In the highest-scoring article, one phrase in a plot summary accounted for the entire score of 7.7. Read the sentence before editing a short text on the strength of its score.

This follow-up to [issue #11](https://github.com/Davmunrey/anti-slop-index/issues/11) adds press coverage to the [earlier Wikipedia check](../2026-12-08-wikipedia-es/README.md). We kept the rules unchanged.

## What matched

We inspected all seven matches in context. Each came from a different article. The table pairs article length in words with the score returned for the whole article.

| Rule | Words → score | Reading in context |
|---|---|---|
| E001, contrast | 308 → 6.7 and 584 → 2.1 | One report explained that several people shared a proposal. Another distinguished a payment for lost purchasing power from a pension increase. Both contrasts add information. |
| E002, significance | 261 → 7.7 | A plot summary stressed the influence of past events without explaining how they shaped the story. A concrete example could help here. |
| E009, punctuation | 230 → 4.3 | An exclamation in reported speech lacked an opening mark. The rule skips some quotation styles but matched this passage inside straight double quotes. Check the source before changing a quotation. |
| E012, vocabulary | 738 → 0.0, 836 → 0.0 and 138 → 3.0 | A sports report described a tournament upset, an interview discussed highlighting a candidate’s strengths and a column used an adjective to describe a programme. Each used just one term from the list. |

The other eight rules had no matches. The mean of the 168 article scores was 0.14. A match can carry less weight in a longer text. The scorer prorates an allowance per 1,000 words and uses a minimum length of 200 words. For the 138-word article, E012 allowed 0.4 of a hit. The remaining 0.6 divided by 0.2 gave 3.0. Even a single word can score under this rule.

## Language selection and limits

We forced `writing-es` for every article and tested automatic selection separately. All 152 articles with at least 50 language-detection tokens selected `writing-es`. The 16 shorter pieces defaulted to English. For a short Spanish draft, pass `--domain writing-es` or select Spanish in the editor.

This is the complete test split of one news corpus. It contains 1,721 sentences and 46,255 scorer words. The extraction preserves sentence boundaries but supplies no Markdown headings or list structure. It offers little evidence about formatting checks, informal conversation or other varieties of Spanish. The sample contains no model-generated comparison group. The scores describe wording and cannot establish authorship.

## Reproduce the check

Use [Anti-Slop Index at f77d3e1](https://github.com/Davmunrey/anti-slop-index/tree/f77d3e131b3f68977ed8f16cc3ff4fde2311f6b1) and the [Spanish AnCora test split](https://github.com/UniversalDependencies/UD_Spanish-AnCora/blob/bbe2fd7d52df5fba35fe929825ae27e5703121a0/es_ancora-ud-test.conllu) from Universal Dependencies 2.9, released in November 2021. Its Git blob ID is `f5dcb0edcea8138324fe45258a8f9a9c85b5bdfa`. The [corpus record](https://github.com/UniversalDependencies/UD_Spanish-AnCora/blob/bbe2fd7d52df5fba35fe929825ae27e5703121a0/README.md) lists the genre and CC BY 4.0 licence.

From the project root, replace the filename below with the path to the downloaded file. The command keeps one temporary file per article and prints counts without excerpts. The article and sentence numbers start at one. Use those positions to inspect each match in the downloaded file.

```bash
python3 - es_ancora-ud-test.conllu <<'PY'
from collections import Counter
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
import subprocess
import sys

sys.path.insert(0, "scorer")
import slop_score as scorer

docs = []
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if line.startswith("# newdoc id = "):
        docs.append([])
    elif line.startswith("# text = "):
        docs[-1].append(line[9:])

rules = scorer.load_rules("writing-es")
routes, scores = Counter(), []
print("Sentences", sum(map(len, docs)))
with TemporaryDirectory() as folder:
    for i, lines in enumerate(docs):
        text = "\n".join(lines)
        Path(folder, f"{i:03}.txt").write_text(text, encoding="utf-8")
        tokens = scorer._WORD.findall(scorer.prose_view(text))
        group = "eligible" if len(tokens) >= scorer.MIN_GUESS_WORDS else "short"
        routes[group, scorer.localise(["writing"], text)[0]] += 1
        report = scorer.score_text(text, "writing-es", rules)
        scores.append(report["score"])
        for hit in report["findings"]:
            print(hit["id"], report["size"], hit["hits"], report["score"],
                  "article", i + 1, "sentence", hit["examples"][0]["line"])
    subprocess.run([sys.executable, "scripts/false_positives.py", folder,
                    "--domain", "writing-es", "--examples", "0"], check=True)

print(routes)
print("Positive scores", sum(x > 0 for x in scores))
print("Mean and maximum", round(mean(scores), 2), max(scores))
PY
```

## Corpus credit

Taulé, M., M. A. Martí and M. Recasens (2008). *AnCora: Multilevel Annotated Corpora for Catalan and Spanish*. Sixth International Conference on Language Resources and Evaluation, Marrakesh.
