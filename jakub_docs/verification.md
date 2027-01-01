# Verification

## 2027-01-01 · Local candidate from 68b686e

Windows, Python 3.12.10, Git 2.56, Git Bash, Node 26.13, jq 1.8.2, PyYAML 6.0.3 and actionlint 1.7.12. The hosted workflow selects Node 24. Run from the template root with Git, Bash, Node, npm, jq and actionlint on PATH and PyYAML installed in an isolated Python environment.

```sh
python -m pip install PyYAML==6.0.3
python -m unittest discover -s tests -v
actionlint
git diff --check
```

[Pipeline tests](../tests/test_pipeline.py) use disposable Git repositories and a real merge revert. [Pages tests](../tests/test_pages.py) run shell snippets with simulated API responses and a dependency-free npm fixture.

- Verified all five installations, repeat installation, conflict preservation, protected checkout refusal, relative Markdown links and workflow linting. The custom profile fails until configured.
- Checked all 16 combinations of success, failure, cancellation and skip for the two gate dependencies. Tested wrong sources, forks, missing or mismatched dev runs and a matching green commit.
- Built a sample static site offline and checked that a failing npm test and empty output fail. Rejected invalid recovery sources, non-main refs and superseded deployments. Verified selection of the prior run attempt.
- Staged a revert in a fresh worktree. The prior application content returned, the newer unrelated dev file remained and unsaved work in the first checkout was unchanged.

## Before calling this production-ready

1. Follow [activation](../.ci/README.md#activate-protection-once-per-repository) in a disposable GitHub repository. Record the effective rules, gate names, failed PR and passing promotion links. Confirm the integrated dev run is discoverable before main promotion.
2. Run real projects on their target runners. Rust compilation across operating systems, Xcode simulator selection, the hosted Actions runtime and provider credentials have not been tested locally.
3. Deploy two distinguishable test sites with approval. Restore the first by run ID, verify live content and confirm Git history stayed unchanged. Record the site URL, source SHA, run IDs and smoke tests. Exercise the follow-up source revert through dev and main.

No remote settings, pushes, PRs, deployments or live rollbacks were performed in local verification.
