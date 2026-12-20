# StrictLock — working notes for Claude

StrictLock is a set of small, standalone safety modules for AI agents. Its main idea is to move a rule out of prose and into code that runs before the agent acts: for example, `plan-gate` checks each edit or command against a written plan and refuses anything the plan doesn't list. `README.md` has the module table.

## What a session can't see from the code

- **This is a public repo with a published npm package** (`eslint-plugin-strictlock`). Never put secrets, keys, tokens, UUIDs, or paths from a personal machine (a home-folder path) in any file. The `spill-gate` module checks this at commit and push; its allowlist is `.spill-gate-allow`.
- **Every claim in the README and docs must be true and backed by code and a passing test.** A "claims-truth" pass (2026-10) reworded the claims that weren't. Don't strengthen wording unless a test backs it; the record is `dev/CLAIMS-FIX-SPEC.md`.
- **Each module stands alone.** Someone should be able to adopt one without the others, so don't add a hard dependency of one module on another, and don't add machine-specific defaults. It is configured through environment variables, or through ESLint rule options for the plugin.
- **Code must work on Windows, macOS and Ubuntu**, and on the older Python versions CI tests. CI is the gate, so a change isn't done until CI is green on all three.

## Where things stand

`dev/STATE.md` is the shared status file and the place to start. It also holds the next action and open threads. `dev/BACKLOG.md` lists unfinished work, and `roadmap.md` lists planned modules. Tim's private notes on the project are on its portfolio card in his vault, which is not in this repo.

## Run the tests

- Python modules: each module has a `tests/` folder, run with `python`, for example `python plan-gate/tests/test_plan_gate.py`.
- Shell module: `bash commit-msg-gate/tests/test_commit_msg_gate.sh`.
- ESLint plugin: `npm test` in `eslint-plugin-strictlock/`.

## Who decides what

Tim decides direction: which modules exist, what the project claims, and how it is positioned. Claude does the mechanical work and says when it is treating something as mechanical. An agent may merge its own pull request into `main` once every required check is green (decision 13 in `dev/DECISIONS.md`, 2026-12-20). Never bypass a check: a red or missing check means report the pull request, don't merge it. Publishing to npm and bumping a version stay with Tim.
