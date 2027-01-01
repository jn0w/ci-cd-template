# 2027-01-01 · One release policy across different projects

Local implementation on `feat/reusable-ci-cd` from `dev` at `68b686e`. Hosted checks and production rollout remain pending.

## Why copy the workflows?

An app should be able to update its build without changing the route to production. A central workflow referenced by a moving branch could change all consumers at once. Pinning a central workflow avoids drift but adds cross-repository access and release coordination. We chose a Python installer and [local reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows). Projects can inspect and test every change before adoption. The cost is reviewing upgrades in each project. Reconsider a versioned central workflow if maintaining copies becomes the main source of drift.

## What prevents a bad merge?

A push run tests the branch. A PR run checks the result of combining it with the target. Paying for both catches integration failures and creates a record for the exact integrated dev commit. Main PRs query the [workflow runs API](https://docs.github.com/en/rest/actions/workflow-runs) for that commit. API errors, incomplete runs and mismatches block promotion.

GitHub can [accept skipped checks](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions). A final job always inspects both dependencies and returns failure unless both succeeded. Distinct names prevent a push or dev check from satisfying the main requirement. The repository must activate the two rulesets. A maintainer must also review CI changes because a contributor able to change workflow definitions can change what a check means.

[Strict checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) require the latest base. Merge commits preserve release ancestry and support a single inverse change. Each release adds a merge commit to main, so sync it back through a task PR to dev. This extra PR keeps the release path explicit. Solo projects default to zero required human approvals. Increase that count and require workflow owners when independent reviewers are available.

## Release and recovery

GitHub Pages gives static sites a working implementation without a vendor secret. The tested site is archived once, then deployed with limited permissions. A manually selected green main run can supply a prior artifact for fast recovery. Deployment state can temporarily differ from Git. The source revert repairs the history through normal checks while preserving unrelated dev work. For services, add health checks and a data migration plan before enabling delivery. Mobile stores and desktop installers need separate signing and distribution policies.

See the [runbook](../.ci/README.md) for exact controls and [verification record](verification.md) for evidence.

## 2027-01-01 · Release source for new installations

Use the verified main commit of this repository for new projects. Record its full SHA so an agent can reproduce the installation after main advances. A local checkout may be on a task branch, so compare it with the fetched release before running the installer. Existing projects keep their reviewed files until an explicit upgrade.

## Existing project migration

2027-01-01 · A successful pipeline can still omit important tests. The [migration guide](../.ci/MIGRATION.md) requires agents to compare collected suites and asserted behaviors before and after adoption. Existing coverage thresholds remain in force. A single percentage across languages would miss differences in instrumentation and critical behavior.

All profiles include the guide so the target project retains the procedure. Previewing files in a separate Git directory costs a manual comparison but preserves existing workflows, host settings and stronger checks. The installer cannot assess application risk or activate repository settings. The agent records evidence and any incomplete stage in the target project.

Local verification on `docs/existing-project-migration` from dev `f21fef4` used the [test commands](verification.md). The preview test initially failed because the guide was absent. After adding it to shared files, all 17 tests and actionlint passed. The documented CLI preview produced a lintable workflow in a temporary directory. Direct installation against a conflicting workflow refused to write and preserved the original. No live project was migrated.
