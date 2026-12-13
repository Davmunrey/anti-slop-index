# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""A read-only view over public counts and the editorial evidence in the index."""
import json

from common import REPO_URL, ROOT, load_config, load_entries
from project_listing import MIN_PROJECT_STARS, listed_project
from site_frame import asset, footer, intro, start
from star_history import analytics


def build():
    history = json.loads((ROOT / "research/star-history/bootstrap.json").read_text(encoding="utf-8"))
    analytics(history)  # Reject a malformed bootstrap during the build as well as at collection time.
    areas = {item["id"]: item["title"] for item in load_config()["domains"]}
    catalog = {}
    for _, entry in load_entries():
        if listed_project(entry):
            catalog.setdefault(entry["repo"], []).append(
                dict(area=areas[entry["domain"]], evidence=entry["evidence"], summary=entry["summary"],
                     archived=entry.get("stats", {}).get("archived", False)))
    # Preserve the original observations for deltas, including a project crossing the threshold.
    names = {name.lower(): name for name in catalog}
    snapshots = {day: {names[repo.lower()]: count for repo, count in values.items() if repo.lower() in names}
                 for day, values in history.items()}
    payload = json.dumps(dict(catalog=catalog, history=snapshots, minimum=MIN_PROJECT_STARS),
                         separators=(",", ":")).replace("<", "\\u003c")
    description = ("Compare directory projects with at least "
                   f"{MIN_PROJECT_STARS} GitHub stars on the selected date. See daily, weekly and 30-day changes.")
    page = start("Repository trends · Anti-Slop Index", description, "trends", asset("trends.css"))
    return page + intro("Repository", "trends.", description) + f"""
<section class="paper tracker" aria-label="Public GitHub star counts">
<noscript>Enable JavaScript to sort the readings, or <a href="{REPO_URL}/tree/main/research/star-history">read the historical counts</a>.</noscript>
<div class="filters" hidden>
<label>Repository or task<input class="field" placeholder="Try code review" type="search" maxlength="160" id="search"></label>
<label>Area<select id="area" class="field"><option value="">All areas</option></select></label>
<label>Evidence<select id="evidence" class="field"><option value="">Any evidence</option>
<option value="verified">Tests, evals or benchmark</option><option>benchmark</option>
<option>evals</option><option>tests</option><option>examples</option><option>none</option></select></label>
<label>Snapshot<select id="date" class="field"></select></label>
<label>Period<select id="period" class="field"><option value="1">1 day</option>
<option value="7">7 days</option><option value="30">30 days</option></select></label>
<label>Order<select id="order" class="field"><option value="gains">Biggest gains</option>
<option value="losses">Biggest drops</option><option value="rate">Growth rate</option>
<option value="stars">Most stars</option></select></label>
</div>
<div class="controls"><div><p id="count" role="status"></p><p id="source"></p></div>
<button class="secondary" id="export" hidden>Export JSON</button></div>
<div id="results"></div>
<button class="text-action" id="more" hidden>Show more</button>
</section>
<section class="method">
<h2>How to read the changes</h2>
<p>Each row counts a repository once. Open it for the indexed use cases and the dated totals.
A dash means a comparison date is missing. We keep earlier counts below {MIN_PROJECT_STARS} to measure
the change. Growth rates need a positive starting count. Star counts do not affect editorial verdicts.</p>
<p>The daily job reads public GitHub totals. The page requests the last 60 days of data. An offline copy uses the built-in history. Filter text stays in this tab.
<a href="{REPO_URL}/tree/main/research/star-history">Dates and method</a> · <a href="../directory/">Read the full reviews</a></p>
</section>
{footer()}
<script type="application/json" id="data">{payload}</script>
<script>{asset("trends.js")}</script>
</body></html>
"""
