# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Build docs/setup/index.html, which opens GitHub's editor with a review workflow already filled in.

The workflows come from the templates in examples/pr-review, so the page always calls the same
release as the guides. The scores come from the same files as the reviewer scores page.
Standard library only.
"""
import json
import re

from common import REPO_URL, ROOT
import bench_page
import site_frame

EXAMPLES = ROOT / "examples" / "pr-review"
SMALL_MODEL = "qwen3:8b"  # The free runner of a private repository has 8 GB of memory.
CSS = """
.setup .sheet{padding:clamp(1.25rem,3vw,2.5rem);max-width:54rem;margin:0 auto}
.setup label{font-weight:600}
.setup .sheet .field{display:block;width:100%;margin:.4rem 0 .3rem}
.setup .where{display:grid;grid-template-columns:minmax(0,1fr) minmax(8rem,12rem);gap:0 1rem}
.setup fieldset{border:0;margin:1.35rem 0 0;padding:0;min-width:0}
.setup legend{font-weight:600;padding:0;margin-bottom:.35rem}
.setup fieldset label{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 .7rem;align-items:start;
font-weight:400;padding:.6rem 0;min-height:44px;cursor:pointer}
.setup fieldset input{width:1.15rem;height:1.15rem;margin:.2rem 0 0;accent-color:var(--blue)}
.setup fieldset span,.setup .hint{color:var(--label-2)}
.setup fieldset strong{display:block;font-weight:600;color:var(--label)}
.setup .hint{font-size:.92rem}
.setup .go{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem 1.2rem;margin-top:1.35rem}
.setup output{display:block;min-height:1.6rem;margin-top:.4rem;color:var(--red-text)}
.setup output.ok{color:var(--label-2)}
.setup pre{margin-bottom:0}
.setup summary{min-height:44px;display:flex;align-items:center;cursor:pointer;color:var(--blue);font-weight:550}
.setup .after{max-width:54rem;margin:2.5rem auto 0}
.setup .after h2{margin-top:2rem}
.setup .after li{margin:.45rem 0}
@media(max-width:34rem){.setup .where{grid-template-columns:minmax(0,1fr);gap:.8rem}}
"""


def _template(name):
    return (EXAMPLES / name).read_text(encoding="utf-8")


def workflows():
    """Return the workflow text for each choice. One review uses its template as it is."""
    model, static = _template("model-review.yml"), _template("anti-slop.yml")
    head, model_job = model.split("\n  review:\n")
    static_job = static.split("\n  review:\n")[1]
    both = (re.sub(r"\Aname: .+", "name: Anti-Slop", head) + "\n  model:\n" + model_job
            + "\n  static:\n" + static_job)
    result = {"model": model, "static": static, "both": both}
    call = re.compile(r"(    uses: \S+/model-review\.yml@\S+\n)")
    for name in ("model", "both"):
        text, count = call.subn(rf"\1    with:\n      model: {SMALL_MODEL}\n", result[name])
        if count != 1:
            raise ValueError("The model review template must call its workflow once.")
        result[name + "-small"] = text
    return result


def expectations(sets=None):
    """State what the free review finds, with the numbers of the scores page."""
    sets = bench_page.rows() if sets is None else sets
    new, undone = bench_page.introduced(sets)["report"], bench_page.headline(sets)["report"]
    return (f'On {new["defects"]} commits that brought a bug in, the free model review named the right cause for '
            f'{new["detected"]} ({round(new["recall"] * 100)}%), and {round(new["precision"] * 100)}% of its findings '
            f'were correct. On {undone["defects"]} pull requests that undid a fix, it named {undone["detected"]} '
            f'({round(undone["recall"] * 100)}%), and {round(undone["precision"] * 100)}% were correct. '
            f'These scores are for qwen3:14b, not for the smaller {SMALL_MODEL}. '
            'Treat each finding as a lead to check.')


def build(base_css, mark, credit=None):
    guide = f"{REPO_URL}/blob/HEAD/examples/pr-review"
    files = workflows()
    data = json.dumps(files).replace("<", "\\u003c")
    return "\n".join([
        site_frame.start("Set up pull request reviews · Anti-Slop Index",
                         "Add a free code review to a GitHub repository. Name the repository, and GitHub opens with "
                         "the workflow filled in. No account with us and no API key.", "setup", CSS,
                         base_css=base_css, mark=mark),
        site_frame.intro("Review your next", "pull request.",
                         "Name your repository. GitHub opens with the workflow filled in, and you commit it. "
                         "There is no account to create with us and no API key."),
        f"""<section class="sheet paper" aria-label="Set up">
<noscript><p>This form needs JavaScript. Without it, copy <a href="{guide}/model-review.yml">model-review.yml</a> into <code>.github/workflows/</code> on your default branch.</p></noscript>
<form id="setup" autocomplete="off" novalidate>
<div class="where">
<div><label for="repo">Repository</label>
<input class="field" id="repo" type="text" placeholder="owner/name or its GitHub link" autocapitalize="none" spellcheck="false" aria-describedby="state"></div>
<div><label for="branch">Default branch</label>
<input class="field" id="branch" type="text" value="main" autocapitalize="none" spellcheck="false" aria-describedby="state"></div>
</div>
<fieldset>
<legend>Reviews</legend>
<label><input type="checkbox" id="model" checked><span><strong>Free model review</strong>
An open-weight model reads each pull request on your GitHub runner and comments. It never blocks a merge.</span></label>
<label><input type="checkbox" id="static"><span><strong>Static review</strong>
Linters, an import map and the business examples you write down. Its check fails on findings that the pull request introduces.</span></label>
</fieldset>
<fieldset>
<legend>Repository type</legend>
<label><input type="checkbox" id="private"><span><strong>It is private</strong>
Each review then uses your Actions minutes. GitHub’s standard runner has less memory there, so the workflow asks for the smaller <code>{SMALL_MODEL}</code>.</span></label>
</fieldset>
<div class="go">
<a class="action" id="open" href="{guide}/model-review.yml" target="_blank" rel="noopener">Open in GitHub</a>
<button class="text-action" id="copy" type="button">Copy the workflow</button>
</div>
<output id="state" aria-live="polite"></output>
<details>
<summary>Read the file before you commit it</summary>
<p class="hint">Save it as <code>.github/workflows/anti-slop.yml</code> on your default branch.</p>
<pre tabindex="0" aria-label="Workflow file"><code id="file"></code></pre>
</details>
</form>
</section>
<section class="after" aria-label="After you commit">
<h2>Get your first review</h2>
<ol>
<li>Commit the file to your default branch. If the branch is protected, GitHub offers to open a pull request instead.</li>
<li>Open a pull request, or go to one that is already open and post <code id="command">/anti-slop model</code> as its own comment.</li>
<li>Follow the run in the Actions tab. The model runs on a CPU, so allow time: on this project in December 2026, a review took from 3 to 49 minutes.</li>
</ol>
<h2>What it can reach</h2>
<p>The workflow can read the repository’s contents and write to its pull requests. Its only credential is the token GitHub issues for each run. It reads the pull request as data and never runs its code. The model runs on the runner, so your code is not sent to us or to a model provider.</p>
<p>This page sends nothing. The repository name stays in your browser until you open GitHub. To uninstall, delete the file.</p>
<h2>What to expect</h2>
<p>{site_frame.esc(expectations())} <a href="../bench/">See every score</a>.</p>
<p><a href="{guide}/model-review.md">Model review guide</a> · <a href="{guide}/README.md">Static review guide</a> · <a href="{guide}/model-review.md#use-your-own-runner-and-a-larger-model">Use your own runner</a></p>
</section>""",
        site_frame.footer(),
        f'<script type="application/json" id="workflows">{data}</script>',
        f'<script>{site_frame.asset("setup.js")}</script>',
        "</body></html>",
        "",
    ])
