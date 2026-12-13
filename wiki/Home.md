## Can two customers book the same seat?

A customer is paying for C4. The seat is on hold. A patch checks only whether the seat has sold. [Open the interactive review](https://davmunrey.github.io/anti-slop-index/#playground), select **C4** and switch between **Base** and **Change**. The second booking goes from **409** (conflict) to **201** (created).

Choose **Apply fix**, then **Run checks**. Only a free seat should return 201. The demo reads predictions calculated when the site was built. It sends no booking requests.

[Replay the case locally](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started) or [open a sample pull request report](https://davmunrey.github.io/anti-slop-index/reports/).

## Try the latest checks

A shipping rule changed. The invoice code stayed the same. [Trace the extra €3.99 and generate regression tests](https://github.com/Davmunrey/anti-slop-index/wiki/Business-rules#follow-a-charge-across-files). For an open PR, [ask the bot which tests to run](https://github.com/Davmunrey/anti-slop-index/wiki/Pull-request-reviews#ask-about-the-current-commit).

## Pick a review task

| I want to… | Start here |
| --- | --- |
| Reproduce a bug without installing linters | [Getting started](https://github.com/Davmunrey/anti-slop-index/wiki/Getting-started) |
| Get a review on each push or host a private GitHub App | [Pull request reviews](https://github.com/Davmunrey/anti-slop-index/wiki/Pull-request-reviews) |
| Protect free shipping on orders of exactly €50 | [Business rules](https://github.com/Davmunrey/anti-slop-index/wiki/Business-rules) |
| Check a page or an HTTP response | [Visual and runtime checks](https://github.com/Davmunrey/anti-slop-index/wiki/Visual-and-runtime-checks) |
| Compare two fixes and record a decision | [Team console](https://github.com/Davmunrey/anti-slop-index/wiki/Team-console) |
| Reproduce a test run or report a security issue | [Testing and security](https://github.com/Davmunrey/anti-slop-index/wiki/Testing-and-security) |
| See which bugs the checker missed and what to test next | [Roadmap](https://github.com/Davmunrey/anti-slop-index/wiki/Roadmap) |

For a draft, [open the writing editor](https://davmunrey.github.io/anti-slop-index/review/#blank). For instructions to give an agent, [choose a skill](https://davmunrey.github.io/anti-slop-index/skills/#skill-writing) or [browse the project directory](https://davmunrey.github.io/anti-slop-index/directory/#index).

To correct a guide, propose a change to its Markdown file under [wiki/](https://github.com/Davmunrey/anti-slop-index/tree/main/wiki) in the main repository.
