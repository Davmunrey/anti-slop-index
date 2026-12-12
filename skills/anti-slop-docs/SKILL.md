---
name: anti-slop-docs
description: Use when writing or reviewing developer documentation. Covers READMEs, quickstarts, CLI and API reference, migrations, runbooks and troubleshooting. Checks each instruction against the supplied facts and gives the reader a way to verify the result.
---

# Documentation a developer can follow

## Establish the facts

1. Identify the reader, their starting state and the result they need. Keep the requested format, length and scope. For an edit, preserve unrelated content. For a review, point to each faulty passage and give the smallest correction the evidence supports.
2. Before drafting, match each material claim to a supplied fact or a source for the target release. Check the manifest for the package name, the parser for flags, the schema for fields and the tests for behavior. Keep the user's restrictions, including things the product cannot do. Separate plans from shipped features.
3. When sources disagree, check which version and environment each describes. If a necessary fact is still missing, name it and explain which step it blocks. Ask one focused question if the answer changes the procedure. Omit unsupported extras, including plausible defaults, links, license terms and performance claims.

## Give the reader one path

4. Open a README with what the reader can accomplish and a concrete example. Put the first useful result ahead of feature lists, badges and contributor instructions. Link to existing details once. Drop empty sections and headings that only announce what follows.
5. For a quickstart, choose one supported route. State the required version, permissions, files and working directory where they matter. Number dependent steps. Begin each with an action. Put the condition before a branch and label optional work.
6. Carry one small input through setup, use and inspection. Include the imports and initialization it needs. Keep copyable input separate from output. Explain each value the reader must replace where it first appears. Use a placeholder for every secret.
7. For reference, organize by the public command, option or field. Preserve spelling and case. Give supported types, units, required values, exclusions, defaults, side effects and errors where known. Distinguish an example value from a default.

## Make the outcome checkable

8. Give a specific check the reader can perform and the observable sign of success. Match it to the promised result. If the task exports rows, inspect the exported rows. A successful installation proves only that the tool installed. Quote exact output only when supported.
9. For migrations, identify the supported transition. Pair each breaking change with its replacement and show the order of changes. Before a risky step, state what it can overwrite, what to preserve and when to stop. Include a verification point before cleanup.
10. Tie recovery to the last completed step. Specify what a retry, downgrade or restore can recover and what it loses. Before a retry, name the exact state that permits it. Say when to stop. Give a return path only for states where it is supported. If the change is irreversible, say so before it happens.
11. For troubleshooting, lead with the observed symptom or exact error. Start with a low-risk check that distinguishes likely causes. For each supported result, give the corresponding fix and repeat the original check. When evidence runs out, say what to collect or whom to contact if known.

## Check the page

12. Follow the steps from the stated starting state using only the page. Test examples safely when possible. Check links, names and expected results against the same release. Correct hidden prerequisites and stale instructions. Distinguish what you ran from what you inferred. Keep review notes outside the finished document when the user asks for copy alone.

---
From Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), CC BY 4.0. Keep this line in copies and adaptations.
