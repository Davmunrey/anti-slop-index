# Sources for anti-slop-docs

The skill uses original wording. We read the linked guides and worked examples on 2026-12-12. The table counts a project once even when several of its pages describe a rule.

| Rule | What the sources support | Independent sources |
|---|---|---|
| 1 | Identify the reader, goal and requested format. Limit changes to the task. | Anthropic, stage 1 and targeted edits in stage 2. NateBJones-Projects, documentation contract. Diátaxis, how-to guides. |
| 2 | Check the actual interface and release. Separate proposed and current behavior. | NateBJones-Projects, documentation contract and CLI guidance. mblode, manifest checks. Google, updating docs with code and archiving design proposals. |
| 3 | Resolve version differences, ask about missing context and qualify unsupported claims. | GitHub Docs, version checks. anivar, version policy. NateBJones-Projects, documentation contract. mblode, questions the code cannot answer. |
| 4 | Give newcomers a short example, then link to details. Keep contributor material out of their way. | Google, READMEs and documentation practices. mblode, README guidance. GitHub Docs, quickstarts. |
| 5 | Name the prerequisites, put actions in dependency order and separate optional work. | GitHub Docs, quickstarts and procedural steps. Diátaxis, logical sequence in how-to guides. NateBJones-Projects, writing standard. |
| 6 | Provide a complete example, explain substitutions and prevent accidental copying of output or secrets. | anivar, working examples. GitHub Docs, commands and placeholders. NateBJones-Projects, technical text. |
| 7 | Organize reference by public interface. Give exact constraints and distinguish examples from the contract. | Diátaxis, reference. NateBJones-Projects, API and CLI reference. anivar, reference pages. |
| 8 | Connect the promised result to an observable check. | Diátaxis, visible results in tutorials. GitHub Docs, checking the running MSSQL image after a patch. Kubernetes, verifying cluster state. |
| 9 | State the upgrade range, prerequisites, order, risks and checks before cleanup. | Kubernetes, upgrade plan and verification. GitHub Docs, primary and replica upgrade order. NateBJones-Projects, migration guides. |
| 10 | Base recovery on the actual state and distinguish retry, rollback and restore. | Kubernetes, recovery after interruption and the limits of local backups. GitHub Docs, different recovery paths for patch and feature releases. NateBJones-Projects, operations runbooks. |
| 11 | Start with the observed failure, check the cause and verify the remedy. A known issue can have no workaround. | GitHub Docs, troubleshooting and MSSQL recovery. NateBJones-Projects, troubleshooting. Kubernetes, checking the package repository when a version is missing. |
| 12 | Try the task without private context, test examples against the target release and state the limits of the checks. | Anthropic, reader testing. anivar, working examples. GitHub Docs, version checks. NateBJones-Projects, verification and delivery. |

## Sources read

| Project | Files at the revision we read |
|---|---|
| NateBJones-Projects | [developer documentation](https://github.com/NateBJones-Projects/developer-documentation-skill/blob/5a68d19b8f20fe5cee4a97f7b00f3dc9441bc1f6/SKILL.md), [document types](https://github.com/NateBJones-Projects/developer-documentation-skill/blob/5a68d19b8f20fe5cee4a97f7b00f3dc9441bc1f6/references/documentation-types.md), [writing standard](https://github.com/NateBJones-Projects/developer-documentation-skill/blob/5a68d19b8f20fe5cee4a97f7b00f3dc9441bc1f6/references/writing-standard.md) |
| GitHub Docs | [quickstarts](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/contributing/style-guide-and-content-model/quickstart-content-type.md), [style guide](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/contributing/style-guide-and-content-model/style-guide.md), [version checks](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/contributing/writing-for-github-docs/versioning-documentation.md), [troubleshooting](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/contributing/style-guide-and-content-model/troubleshooting-content-type.md), [upgrade order](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/admin/upgrading-your-instance/performing-an-upgrade/upgrading-with-an-upgrade-package.md), [restoring an upgrade](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/admin/upgrading-your-instance/troubleshooting-upgrades/restoring-from-a-failed-upgrade.md), [MSSQL recovery](https://github.com/github/docs/blob/9fb65586695730468eb620cc391d312f00094793/content/admin/upgrading-your-instance/troubleshooting-upgrades/recovering-from-the-mssql-cu28-update.md) |
| Kubernetes | [upgrading kubeadm clusters](https://github.com/kubernetes/website/blob/cc19388ff745f6e1c5e887d228308c10290fcb22/content/en/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade.md) |
| Anthropic | [doc coauthoring](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/doc-coauthoring/SKILL.md) |
| Google | [READMEs](https://github.com/google/styleguide/blob/6bd108a865999fd4b3233d4b2879e4832cac0ee9/docguide/READMEs.md), [documentation practices](https://github.com/google/styleguide/blob/6bd108a865999fd4b3233d4b2879e4832cac0ee9/docguide/best_practices.md) |
| Diátaxis | [how-to guides](https://github.com/evildmp/diataxis-documentation-framework/blob/957c09ca40b4a1edc23874f713e01937d50d54d5/source/how-to-guides.rst), [reference](https://github.com/evildmp/diataxis-documentation-framework/blob/957c09ca40b4a1edc23874f713e01937d50d54d5/source/reference.rst), [tutorials](https://github.com/evildmp/diataxis-documentation-framework/blob/957c09ca40b4a1edc23874f713e01937d50d54d5/source/tutorials.rst) |
| mblode | [README guidance](https://github.com/mblode/agent-skills/blob/85c4008a211563c76cb2017fd1fb1f1aa07c682c/skills/ghostwriter/references/readme.md) |
| anivar | [working examples](https://github.com/anivar/developer-docs-framework/blob/2c560867eb1abaf94b409a4e762b1c74f1cf91ef/rules/style-code-examples-must-work.md), [version policy](https://github.com/anivar/developer-docs-framework/blob/2c560867eb1abaf94b409a4e762b1c74f1cf91ef/rules/gov-version-strategy.md), [reference pages](https://github.com/anivar/developer-docs-framework/blob/2c560867eb1abaf94b409a4e762b1c74f1cf91ef/rules/write-reference-describe-only.md), [first working result](https://github.com/anivar/developer-docs-framework/blob/2c560867eb1abaf94b409a4e762b1c74f1cf91ef/rules/dx-time-to-hello-world.md) |

## Editorial choices

- mblode ties badge counts and sections to distribution channels. We kept the focus on first use and left the layout to the project.
- Diátaxis allows an experienced reader to start midway through a task. A quickstart needs enough setup to reproduce its result. The skill makes that distinction through the reader's starting state.
- Kubernetes documents a retry for an operation it identifies as safe to repeat. GitHub documents a case that requires restoring a snapshot. These examples support checking the specific recovery conditions. Neither procedure is a general remedy.
- A clean documentation build can still contain an example that fails. The skill asks for a check of the outcome and keeps the author's verification notes separate from copy intended for publication.
