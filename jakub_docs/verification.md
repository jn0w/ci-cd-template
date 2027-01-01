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

## 2027-01-01 · Hosted web profile acceptance

Exercised installer revision [11e3e83](https://github.com/jn0w/ci-cd-template/commit/11e3e830ed72de324c36117494cfe53bab5d4bd6) on a fresh public [test repository](https://github.com/jn0w/testing-repo) from b30f7ad. GitHub-hosted Ubuntu ran Node 24, npm and two dependency-free tests. Both strict rulesets were active with zero bypass actors. The Pages environment allowed only the main branch.

| Test | Result |
| --- | --- |
| Fail one assertion on [PR 1](https://github.com/jn0w/testing-repo/pull/1) | [npm test and the dev gate failed](https://github.com/jn0w/testing-repo/actions/runs/53156597421). GitHub marked the PR blocked. |
| Correct HTML and try the same feature directly against main | [PR 2](https://github.com/jn0w/testing-repo/pull/2) passed site checks but [failed policy and the main gate](https://github.com/jn0w/testing-repo/actions/runs/53156716851). Closed without merging. Overlapping PRs also caused a [dev gate incident](postmortems.md). |
| Promote the exact integrated [dev ea473c7](https://github.com/jn0w/testing-repo/actions/runs/53156913457) | [PR 3](https://github.com/jn0w/testing-repo/pull/3) passed. [Main 382c9f7](https://github.com/jn0w/testing-repo/actions/runs/53157015381) automatically published release 1. |
| Sync main and repeat with a hidden marker | [PR 4](https://github.com/jn0w/testing-repo/pull/4) integrated [dev 4e5ffce](https://github.com/jn0w/testing-repo/actions/runs/53157207854). [PR 5](https://github.com/jn0w/testing-repo/pull/5) promoted it and [main 946f0e3](https://github.com/jn0w/testing-repo/actions/runs/53157329123) published release 2. |
| Select a successful dev run for recovery | [Rejected as intended](https://github.com/jn0w/testing-repo/actions/runs/53157258488). The deploy job was skipped. |
| Select the first, then second successful main run | [Rollback](https://github.com/jn0w/testing-repo/actions/runs/53157420381) restored marker 1. [Return to current](https://github.com/jn0w/testing-repo/actions/runs/53157513944) restored marker 2. The [live URL](https://jn0w.github.io/testing-repo/) returned 200 and body text `test` after each deployment. |
| Prepare a source revert in a temporary clone | The staged tree matched 382c9f7 exactly and both tests passed. No source revert was published. |
| Sync main back via [PR 6](https://github.com/jn0w/testing-repo/pull/6) | [Dev 9f291cc](https://github.com/jn0w/testing-repo/actions/runs/53157546293) passed. Main was an ancestor of dev and both trees matched. |

Verification used the API, Git and HTTP. Direct push rejection was checked through effective rules and bypass settings only. No direct update to a protected branch was attempted after activation. Private repository plans, other hosts, platform toolchains and existing workflow conflicts remain separate acceptance cases.
