# Migrate an existing project to CI/CD

Use this guide when the project owner requests migration. Start with the target project's instructions and the [agent contract](AGENTS.md). Use the [operator runbook](README.md) for settings, troubleshooting and recovery. Keep existing projects unchanged during unrelated work.

## 1. Establish the baseline

- Verify the repository, visibility, remotes, worktrees, current checks and open releases. Protect local changes. Read the project's tests, incident history and release instructions. Identify each application, package, runner, lockfile, service and supported platform.
- Fetch the target's refs. Start `chore/ci-cd` or a fresh equivalent from current `origin/dev`. If dev is missing, establish it from verified main with authorization. Never reset shared branches. Review the full difference between dev and main before planning a release.
- Inventory required checks, reviewers, branch restrictions, environment rules, host auto-deploys, signing and recovery procedures. Map each old job to its replacement or retained job. Record credential **names** only. Identify any trigger that can publish on a task push or PR before pushing a test failure.
- Start `jakub_docs/ci-cd-migration.md` in the target project. Link it from `jakub_docs/README.md`. Record the date, starting SHAs, current production version, scope, intended delivery target, prior failures and rollback plan. Keep sensitive output local.

## 2. Audit test coverage before changing CI

Run the project's existing install, lint, type, test and build commands from a clean baseline. Use isolated test data. Save the exact commands, environment and results. Distinguish failures that already existed from migration regressions.

1. Map critical behavior to actual assertions. Include important success and failure paths, incidents, data integrity, access boundaries, upgrades, supported platforms and external dependencies where relevant. Check what each job **collects and runs**. Inspect test filters, ignored failures, exclusions, skipped suites and mocks that hide integration failures.
2. Run the existing coverage tool when available. Record tool, configuration, measured packages, exclusions, covered and total lines or branches, and existing thresholds. Compare like for like after migration. If no instrumented report is available, mark it unmeasured, explain why and provide the behavioral audit. Never infer a percentage from passing test counts.
3. Classify gaps by impact. Add focused tests for uncovered critical paths within scope. For a regression, demonstrate failure before the fix when feasible. For a manual-only check, record the exact steps, observed result and remaining automation gap. Never use live production data for destructive tests.
4. Repeat the audit on the final candidate and compare with baseline. Investigate lost tests, unexplained coverage drops and newly skipped suites. Retain the project's thresholds. Do not invent a universal minimum or silently reduce a threshold to get a green run.

Use one row per critical behavior in the migration record. Replace the illustrative row with evidence from the project.

| Behavior and risk | Baseline evidence | Final test and CI job | Outcome and remaining gap |
| --- | --- | --- | --- |
| Example — save failure could corrupt a file | Only successful saves tested | Simulate write failure and assert original bytes survive in the desktop suite | Record run link, platforms and any missing cases |

Also list per-suite totals for collected, passed, failed and skipped tests, with explanations for unavailable counts. If no tests exist, build meaningful coverage before declaring success. A zero-test run, an unresolved critical gap or an unexplained loss of coverage blocks completion.

## 3. Preview and integrate the template

Use a clean checkout of [jn0w/ci-cd-template main](https://github.com/jn0w/ci-cd-template/tree/main). Verify the remote, fetch main and confirm successful push CI for its exact commit. Read that revision's README and installer. Record the full template SHA and selected [profile](README.md#choose-the-project-checks).

From the target root, with Python 3.10+ and Git, use the actual verified installer path. The example uses `custom`. Replace it with the closest profile when appropriate. For an existing pipeline, generate a preview in a **new, unused sibling directory**.

```sh
git init -b chore/preview ../ci-preview
python C:/projects/ci-cd/install.py ../ci-preview custom
```

Compare the preview's `.github/workflows/` and `.ci/` against the target. Integrate the reviewed changes on the target task branch. Preserve independent workflows and stronger protections. Never overwrite conflicting files or copy the preview's Git metadata. If there are no existing workflows or conflicting files, direct installation on the task branch is also supported.

```sh
python C:/projects/ci-cd/install.py . custom
```

- Replace the custom failure step with real checks. Match package managers, versions, working directories, test services, timeouts and commands to the target. Include required suites in the gate dependencies or keep their independent required checks. Keep gate names unique and policy paths consistent.
- Preserve the deployment provider. Select `web` only for static npm sites intended for GitHub Pages. Keep approval, environment, signing and secret boundaries. Plan a single production publisher and a tested way back before switching triggers. Avoid publishing from PRs, preview branches or an unverified main commit.
- Link the installed `.ci/AGENTS.md`, `.ci/MIGRATION.md` and `.ci/README.md` from the target's root `AGENTS.md`. Document local commands and operational changes. Review all generated files, lint workflows and rerun the baseline commands.

## 4. Prove the gates and promote

1. With authorization, push the task branch and open one PR to dev. Follow [protection setup](README.md#activate-protection-once-per-repository) for each target before merging. Reconcile existing rules without removing stronger controls. Verify the effective rules and expected GitHub Actions check source.
2. On the isolated PR, use a reversible failing assertion in a real required suite. Confirm the test failed for the intended reason, the dev gate failed, GitHub blocked merging and no production job ran. Save links. Remove only the deliberate fault and confirm all checks pass on the corrected commit. Never merge the negative control. If safe testing is unavailable, report the missing proof.
3. Merge only with authorization. Require successful push CI on the exact integrated dev SHA. Retest the critical flows, repeat the coverage comparison and record evidence. If dev changes, validate the new candidate. Keep one active target per head commit to avoid [ambiguous check results](README.md#when-a-passing-gate-still-shows-as-expected).
4. Review the entire dev-to-main diff. Hold promotion if unrelated work is unready. Disclose automatic deployment before requesting any needed release authorization. Require the main gate on the dev-to-main PR. After an authorized merge verify main CI, any intended deployment, the live version and smoke tests. Sync main back through a task PR to dev.
5. Verify [recovery](README.md#recover-a-bad-release) safely in an isolated environment or disposable clone. Include data compatibility and the previous working artifact. A live rollback requires separate authorization. For CI-only projects document delivery as out of scope.

## 5. Completion decision

Before declaring migration complete, link the dated coverage audit, before-and-after results, job mapping, test failure and correction, effective protections, tested SHAs, PRs and applicable release and recovery evidence. Record any lower-risk gaps with impact and follow-up. Add unexpected incidents to `jakub_docs/postmortems.md`.

Report the last verified stage when approval, permissions, failing checks, missing evidence or a critical gap prevent completion. Distinguish local preparation, enforced PR checks, verified dev integration and production rollout. A coverage audit is mandatory even for a CI-only migration.
