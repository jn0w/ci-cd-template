# CI/CD template

Reusable GitHub Actions for projects that integrate on `dev` and release from `main`.

```text
task branch ── PR + checks ──► dev ── integrated tests ──► dev → main PR
                                                               │
                                            merge + green main CI
                                                               │
                                                static web deployment
```

Every branch push runs project checks. PRs to dev and main test the proposed merge. Production PRs also require a successful dev push run for the exact commit. The web profile publishes the tested static build to GitHub Pages. Other profiles end after verification.

**Enforcement requires one-time GitHub setup in each repository.** The installer copies workflows and ruleset definitions. A maintainer must [activate and verify the rules](.ci/README.md#activate-protection-once-per-repository) to block direct pushes and failed merges.

## Adopt in a new or existing project

**Existing project?** Start with the [migration guide](.ci/MIGRATION.md) to audit test coverage and preview changes before touching the current pipeline.

Use [main](https://github.com/jn0w/ci-cd-template/tree/main) as the release source. Start with a clean checkout of the latest main commit and confirm its push CI succeeded. Record the full commit SHA in the consuming project's engineering notes. Existing installations keep their own copies until you review an upgrade.

With Python 3.10+ and Git, run the following from the parent directory of the target repository. Use a fresh checkout directory for the template. Replace `my-app` with the project root on a task branch from updated dev.

```sh
git clone --branch main --single-branch https://github.com/jn0w/ci-cd-template.git
cd ci-cd-template
git rev-parse HEAD
python install.py ../my-app web
```

| Profile | Included checks | Automatic delivery |
| --- | --- | --- |
| [web](profiles/web/checks.yml) | Node, npm, lint, test, build and static output | [GitHub Pages](profiles/web/pages.yml) on successful main pushes |
| [node](profiles/node/checks.yml) | Node, npm, lint, test and build | Add your server or hosting provider |
| [desktop](profiles/desktop/checks.yml) | Rust formatting, Clippy, tests and release builds on three operating systems | Off |
| [ios](profiles/ios/checks.yml) | Xcode simulator build and tests | Off |
| [custom](profiles/custom/checks.yml) | Fails until project commands are defined | Off |

1. Review the generated `.github/workflows/checks.yml`. Match the project's real package manager, commands, platforms and output. Follow the [project runbook](.ci/README.md) for variables, rulesets and Pages setup.
2. Point the project's root agent instructions to [the installed contract](.ci/AGENTS.md). Keep existing project conventions.
3. Prove a failing test blocks the setup PR, then fix it. Verify the integrated dev run before promotion. Look for failures under **Actions → CI**.
4. For incidents, [restore a prior Pages artifact or prepare a source revert](.ci/README.md#recover-a-bad-release).

The installer refuses conflicting files. For an existing pipeline or later upgrade, generate into a separate task checkout without conflicting files and review the differences. Each project owns its copy. Changes here do not silently change other repositories.

## Maintain this template

This repository's [caller](.github/workflows/ci.yml) and [checks](.github/workflows/checks.yml) verify the template. The installer substitutes the selected project's checks and includes release jobs only for web. See [agent instructions](AGENTS.md) and [engineering notes](jakub_docs/README.md) for verification, design decisions and known limits.
