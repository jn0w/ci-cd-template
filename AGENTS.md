# Maintaining the CI/CD template

Use the project's engineering workflow, including jakub-developer when available. Start a fresh task branch from updated dev. Read the [consumer contract](.ci/AGENTS.md), [runbook](.ci/README.md) and [engineering history](jakub_docs/README.md).

- For a requested migration, follow the [existing project guide](.ci/MIGRATION.md). Keep it available in every installed profile and require a documented before-and-after coverage audit.
- Keep the root CI caller usable in this repository and all installed profiles. The installer reads it verbatim and appends the [web job](profiles/web/publish.job) for the web profile only. The root reusable checks test the template. Consumer profiles replace them.
- Preserve the exact gate names, policy and rulesets together. Treat renaming a workflow, job or artifact as a migration. Check the promotion API path and rollback provenance.
- Keep production permissions confined to the publishing workflow and its calling job. Never deploy from a PR. Document credentials, environment boundaries and recovery for any new host.
- Add a regression test for each failure. Run [local verification](jakub_docs/verification.md), inspect every generated workflow and check relative links in both the template and consumer tree. Keep the installer safe to repeat and preserve conflicting files.
- Update the root README, installed docs, dated engineering history and postmortems as appropriate. Record what was tested locally and what needs hosted verification. Keep changes local pending approval. Do not merge, change remote settings, deploy or trigger recovery without explicit authorization.
