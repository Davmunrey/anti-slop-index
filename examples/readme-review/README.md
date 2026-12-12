# Can someone use your project after reading the first paragraph?

The [original draft](draft.md) scores 20.0. Both rewrites below score zero. Which one tells you what to do next?

| Version | Opening | Score |
| --- | --- | ---: |
| [Shorter](vague.md) | Make your writing better. Put your best work out there. | 0.0 |
| [Ready to try](edit.md) | Check an English README for stock phrases. Run this from your project folder with uv installed. | 0.0 |

The shorter version loses the name of the file and what the check does. The last version gives you a working command and tells you what the output means. Both get the same score. A reader can tell the difference.

## Check your own README

If you have [uv](https://docs.astral.sh/uv/), run this in the folder containing your README.

```sh
uvx --from git+https://github.com/Davmunrey/anti-slop-index@v0.6.0 slop-score README.md
```

The first run downloads the scorer. It reads your file locally. With a checkout of this repository, you can reproduce the table without installing a package.

```sh
python3 scorer/slop_score.py examples/readme-review/draft.md examples/readme-review/vague.md examples/readme-review/edit.md
```

The English rules flag the stock opening (W007) and the phrase that announces the claim (W006). In the draft, deleting the W006 match alone would leave a sentence starting with “that”. Keep the claim, give it a subject and reread the entire sentence. Scores count weighted matches per 1,000 words, with a 200-word minimum for short samples.

## Review a pull request

Copy [readme-review.yml](readme-review.yml) to `.github/workflows/readme-review.yml` in your repository. On a pull request that edits the root README, the job reports matches on new and changed lines. It skips a deleted README. The template pins a newer Action revision than the local command. It omits matched text from the log and job summary. People with access to the run can still see filenames, rule names, line numbers and counts.

The workflow sets no score threshold. A match leaves the build green. If your team runs the check, you can add a [badge](../../scorer/README.md#a-badge-for-your-readme) to your README.

## Share a result

Open the [draft editor](https://davmunrey.github.io/anti-slop-index/review/#blank), paste the original and choose **Set baseline**. Make one edit and select **Share results**. The card includes counts and scores. Your sentences stay in the tab.

If a rule flags a useful phrase, [report a false positive](https://github.com/Davmunrey/anti-slop-index/issues/new?template=false-positive.yml) with a short public example. Remove private names, paths and customer details first.
