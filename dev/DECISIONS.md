# StrictLock — decision record (authorship & design provenance)

This is the ordered, dated log of the **design and architecture decisions** that shape
StrictLock. Its purpose is twofold:

1. **Engineering provenance** — why the suite is shaped the way it is, what was considered,
   and what was rejected, so a future session (or maintainer) can re-derive intent.
2. **Authorship evidence** — StrictLock is built with AI assistance. Under US Copyright
   Office guidance, an AI-assisted work is protectable to the extent of the **human's**
   creative contribution: the selection, arrangement, and modification a human directs. Each
   entry below names the human decider (Tim Downs Mullen / TDM Technologies LLC), the options
   weighed, the decision, and the rationale — i.e. the creative/expressive choices that a
   human authored. The AI implements under that direction.

> Not legal advice. The copyrightability of AI-assisted work is evolving; treat this log as
> contemporaneous evidence of human-directed design, and confirm the IP strategy with counsel.

**Conventions.** Entries are numbered `D-NNN`, chronological (most recent last). "Decided by"
is the human author of record. "Implementation" notes who carried out the mechanical build
under that direction. Entries D-001…D-007 below the dual-mode line were **reconstructed** from
contemporaneous records (`STATE.md` `## Decisions`, `HARVEST-PLAN.md`, and the project memory)
when this log was established on 2026-06-26 — their dates are as recorded in those sources, not
invented here. Every decision from D-008 forward is recorded at the time it is made.

---

## D-001 · Dogfood `externalized-memory`; keep dev-tracking public — 2026-06-22
- **Decided by:** Tim Downs Mullen (TDM Technologies LLC)
- **Context:** StrictLock needed a way to track its own multi-session development.
- **Options considered:** a private/gitignored dev log; an external tracker; **dogfooding the
  product's own `externalized-memory` pattern in-repo, public.**
- **Decision:** track development in-repo, **public** (`dev/` files), using the shared-blackboard
  pattern StrictLock itself ships. `dev/` stays public-safe — no machine paths, usernames, or
  unrelated project internals.
- **Rationale:** the suite should run on its own primitives (credibility), and a public,
  dated trail doubles as priority/provenance evidence.

## D-002 · Adopt the harvest plan — 2026-06-24
- **Decided by:** Tim Downs Mullen
- **Context:** a body of "old-process" agent-governance machinery existed inside HIPAAPath and
  the vault; the question was what, if anything, to extract into the public StrictLock suite.
- **Options considered:** ship nothing / port wholesale / **score each mechanism on two axes
  (dev-usefulness, street-cred) and sequence the winners across waves 0–4.**
- **Decision:** adopt the two-axis-scored, waved harvest plan (`HARVEST-PLAN.md`); **decompose**
  Conductor into its primitives rather than harvesting it whole.
- **Rationale:** lead with cred (marquee IP) and stock the shelves with workhorses; only lift
  pieces a stranger could actually adopt.

## D-003 · Source the concurrency primitives from the vault; scope-lease = Option A — 2026-06-24
- **Decided by:** Tim Downs Mullen
- **Context:** both HIPAAPath and the vault held lease/resolver implementations; they were not
  the same idea twice.
- **Options considered:** harvest the HIPAAPath advisory-mtime versions; harvest the vault's
  git-native CAS versions; for the lease's input source — hard-couple to plan-gate (B) vs. a
  **decoupled path-source primitive with plan-gate as the default adapter (A).**
- **Decision:** source from the **vault** (git-native, 160-test-proven); ship `scope-lease` as
  **Option A** — a standalone path+lock-id primitive, plan-gate plan as the headline default
  adapter, `--paths`/stdin/own-frontmatter as standalone fallbacks.
- **Rationale:** preserves the suite's "every module standalone" promise *and* the
  flagship-extension story (enumerated → enumerated **+ exclusive**); the AI-agnostic layer is
  the pure-git primitive once lifted off the EA-OS glue.

## D-004 · The smoke-only rule ships as a standalone npm package — 2026-06-25
- **Decided by:** Tim Downs Mullen
- **Context:** the `no-smoke-only-assertions` ESLint rule was the one JS member of an otherwise
  Python+shell, zero-dependency suite.
- **Options considered:** fold the JS toolchain into the main repo; **ship the rule as its own
  package** cross-linked as a Gates-family sibling.
- **Decision:** ship `eslint-plugin-strictlock` as a standalone package; published unscoped-public
  under the personal `downsmullen` npm account (transferable to an org later).
- **Rationale:** keeps the rest of the repo dependency-free; the rule still reads as a suite member.

## D-005 · Auto-merge mechanical modules on a clean adversarial verify — 2026-06-25
- **Decided by:** Tim Downs Mullen
- **Context:** the build→verify harness needed a landing policy.
- **Options considered:** every module on explicit human merge; **auto-merge mechanical modules
  once an independent adversarial-verify pass is clean**, marquee items on explicit merge.
- **Decision:** mechanical modules auto-merge on a clean verify; verify agents are **read-only**
  (agents never merge); the fail-closed guard discipline lands them; nothing is pushed without a nod.
- **Rationale:** the verify pilot proved it catches real defects rather than rubber-stamping
  (it found a data-loss bug in sink-resolver), so it can carry the mechanical merges.
- **Update 2026-12-20:** the "agents never merge" part is superseded by [D-013](#d-013--agents-may-merge-their-own-prs-once-every-required-check-passes--2026-12-20).

## D-006 · Defer the marquee (Wave 2) to the end of the queue — 2026-06-25
- **Decided by:** Tim Downs Mullen
- **Context:** the salvage deadline was neutralized (a tag captured every harvest source), so
  run order became a free call.
- **Options considered:** keep numeric wave order (2 before 3/4); **reorder to ship adoptable
  primitives first and run the marquee last.**
- **Decision:** execution order **Wave 3 → Wave 4 → Wave 2**; wave numbers unchanged.
- **Rationale:** ship the portfolio/workhorse pieces first; the marquee stays the highest-cred
  work, just sequenced last by choice.

## D-007 · `test-protection-guard` ships **dual-mode** — 2026-06-26
- **Decided by:** Tim Downs Mullen
- **Context:** Wave 4's one real code gate. The HIPAAPath original is a Claude Code `PreToolUse`
  advisory hook that catches an agent rewriting a correctly-failing test to pass (co-commit
  coupling). Every other Gates member that touches commits ships as a universal git hook.
- **Options considered:**
  - **Faithful `PreToolUse`-only** — exact port; agentic-harness only; would be the lone Gates
    member requiring Claude Code; can never become a CI check.
  - **git `pre-commit`-only** — universal reach, matches sibling gates; drops the
    agent-tool-boundary framing and the inline-to-agent advisory.
  - **Dual-mode (chosen)** — one script, one shared coupling-analysis core, two interchangeable
    I/O shells: a `PreToolUse` door (JSON in → `allow` JSON + inline warning) and a git
    `pre-commit` door (in-tree → stderr warning + exit 0), auto-detected by whether stdin
    carries a tool-call payload, with an env override to force the mode.
- **Decision:** **dual-mode.**
- **Rationale:** faithful (keeps the exact `PreToolUse` behaviour and the inline agent nudge),
  universal (the git door reaches any committer/harness and matches the sibling gates' install
  story), durable (the contract-stable git half backstops the Claude-Code-coupled half), best
  cred (depth *and* breadth — "I run this against my own agents *and* it drops into any repo"),
  and the only path that extends naturally to a CI check on the diff — the real teeth, since the
  guard stays advisory (always allows) in both modes.
- **Implementation:** built by the AI assistant under this direction; genericized from the
  HIPAAPath original (git-resolved repo root; own `TEST_PROTECTION_GUARD` switch; env-configured
  test/source globs + assertion pattern; house `_LOG_DIR`), then independently adversarially
  verified before landing.

## D-008 · eslint-plugin-strictlock wave 2: build two rules first; mutation gate deferred — 2026-10-16
- **Decided by:** Tim Downs Mullen
- **Context:** [`ESLINT-SEMANTIC-RULES-SPEC.md`](ESLINT-SEMANTIC-RULES-SPEC.md) proposed four
  semantic lint rules plus a separate mutation-testing gate for wrong-value assertions.
- **Decision:** build `no-tautological-assertions` and `no-unasserted-result` first. The other
  two (`no-oracle-reuse`, `no-mock-echo`) and the mutation gate (spec §7) are not built now.
- **2026-10-16 — version:** the plugin moves to **0.2.0** (new rules = minor). Tim's call.
- **2026-10-16 — severity:** in 0.2.0 both new rules ship as `warn` in `recommended` and
  `recommended-legacy`; `no-smoke-only-assertions` stays `error`. Promotion to `error` is planned
  for a later release. Tim's call.
- **Re-arguable:** yes — the remaining rules and the mutation gate stay open; the backlog carries
  the mutation gate as a not-now item.

## D-009 · Batch 2026-10-27 rulings: plan-gate bypass values, spill-gate allowlist — 2026-10-27
- **Decided by:** Tim Downs Mullen
- **Context:** batch 2026-10-27 ([`batches/2026-10-27-batch.md`](batches/2026-10-27-batch.md)), lanes A
  (plan-gate hardening, PR #25) and B (spill-gate, PR #24).
- **Decisions:** (1) plan-gate emits no permission decision — Claude Code's own prompt applies —
  when the gate is off, bypassed, or the call is read-only; an explicit `allow` only when the
  active plan approved the call. (2) `worktree_bypass:` honors only the literal `true`; the literal
  `false` means off; every other value is refused, only for plans that count for the session.
  (3) spill-gate's pre-push judges each commit by the allowlist as it stands in that commit, not
  the pushed tip's.
- **Implementation:** builder and reviewer agents under Tim's go on the batch plan; a separate
  push bypass for spill-gate (`SPILL_GATE_PUSH_BYPASS`) followed the house style of
  generated-sink-prepush-gate.
- **Re-arguable:** yes.

## D-010 · All 16 CI checks required on `main`; admin override kept — 2026-10-27
- **Decided by:** Tim Downs Mullen
- **Context:** GitHub auto-merge on PR #26 merged with 4 checks still running, because `main` had no
  branch protection and so no required checks.
- **Options considered:** require all 16 checks; require a smaller set (one Python job per OS plus
  the secret scan); leave `main` unprotected.
- **Decision:** classic branch protection on `main` requiring all 16 check runs by name
  (GitHub Actions), not requiring the branch to be up to date, no review requirement, and **not**
  enforced for administrators — Tim keeps an override.
- **Known costs (accepted):** direct pushes to `main` must also have passing checks; renaming a CI
  job or changing the matrix leaves a required name that never reports, so the protection must be
  updated in the same change; merges wait for the slowest job (~7.5 min).
- **Re-arguable:** yes.
- **Update 2026-12-20 (Tim Downs Mullen):** protection is now enforced for administrators
  (`enforce_admins` on), so the override above no longer applies. Prompted by the Dec 16
  "Rethinking Claude Code best practices" article's point that an agent pushing with the owner's
  token inherits the owner's admin bypass. No review requirement was added (solo maintainer; a
  review rule would need a second reviewer). Nothing else in the rules changed: still the same 16
  required checks, branch not required up to date, no force pushes, no deletions. Applied via the
  GitHub API on 2026-12-20; read back afterwards as `enforce_admins: true`. To undo, turn off
  "Do not allow bypassing the above settings" in Settings > Branches > the `main` rule. Re-arguable: yes.

## D-011 · New CI profile jobs start advisory, not required — 2026-12-20
- **Decided by:** Tim Downs Mullen
- **Context:** the Dec 16 "Rethinking Claude Code best practices" review proposed one PR workflow
  that runs the git-side gates in check mode (spill-gate, generated-sink check, commit-msg check,
  test-protection-guard, plus a diff check for newly added `TEST-CORRECTNESS:` markers and
  `baseline` entries). Required checks on `main` are named in branch protection (see D-010), so
  whether the new jobs join them is a separate call.
- **Options considered:** make the new jobs required from day one; run them advisory first and
  decide on evidence.
- **Decision:** advisory first. The new jobs report on every PR but are not added to the required
  checks. After about 10 PRs have run through them, review whether they stayed quiet on good
  changes (few or no false failures) and then decide whether to make them required. Until then
  the 16 checks in D-010 stay the full required set.
- **Note:** the CI profile is not built yet; this records how it ships once it is.
- **Re-arguable:** yes. The "about 10 PRs" figure is a rough review point, not a hard count.

## D-012 · Keep the wave-2 ESLint rules at `warn`; gather data before promoting — 2026-12-20
- **Decided by:** Tim Downs Mullen
- **Context:** the Dec 16 article review raised promoting `no-tautological-assertions` and
  `no-unasserted-result` to `error`. D-008 had shipped them as `warn` pending real-suite feedback.
- **Decision:** both stay `warn`. Promotion needs a data run: at least 30 hits and at least 90%
  precision per rule, with every hit labeled real or false positive by the main model (no cheaper
  model, no private test text sent elsewhere). Nothing published, no version bump.
- **Result of the first run:** inconclusive. 1 hit from the first rule (2 with e2e files), all
  false positives of one pattern; 0 from the second. See
  [`ESLINT-WARN-TO-ERROR-DATA-2026-12.md`](ESLINT-WARN-TO-ERROR-DATA-2026-12.md). Next: fix the
  pattern, widen the corpus, re-run.
- **Re-arguable:** yes. The 30-hit and 90% figures are a proposed bar, not a fixed rule.

## D-013 · Agents may merge their own PRs once every required check passes — 2026-12-20
- **Decided by:** Tim Downs Mullen, on a voice call (speech recognition may have misheard). His
  reasoning: the repo has no audience yet and the stakes are low. His words: "So go ahead. Merge."
- **Context:** D-005 said agents never merge, and `dev/STATE.md` and `dev/WORK-QUEUE.md` repeated
  "merging to public main stays with Tim". HIPAAPath already lets Claude merge its own PRs once every
  check passes. StrictLock has no audience at the moment, and the stricter rule was costing a manual
  step on every PR. Ruled the same day for PRs #30 and #31.
- **Decision:** an agent may merge its own PR into `main` once **every required check is green** (the
  16 in D-010). Never bypass a check: administrator enforcement is on (D-010 update), so a red or
  missing check blocks the merge for everyone. A red check means that PR is reported, not merged.
- **Stays with Tim:** npm publish and any version bump. Tim named no other exceptions.
- **Not decided (his call):** whether some areas should still need his nod, as HIPAAPath keeps for its
  sensitive surface. Candidates a later review could weigh: changes to branch protection, to the
  required-checks list, or to the safety gates themselves (plan-gate, spill-gate), and anything touching
  releases. Until he names any, the rule has no exceptions beyond publish and version bump.
- **History kept:** dated session entries in `STATE.md` that say "merge stays with Tim" describe what
  was true then and are left as written. Pushing a branch for a PR is covered by the close-out routine.
- **Re-arguable:** yes.

## D-014 · Public-corpus data run: result and recommendation — 2026-12-20
- **Decided by:** nobody yet. The run changes nothing: both rules stay at `warn` under D-012. The
  next steps below are a recommendation for Tim. The run itself was authorized by Tim the same day
  (corpus off hold, 10 public projects, no publish, no version bump).
- **Result:** 10 public projects, 1,685 test files. `no-tautological-assertions`: 23 hits, 22 correct
  (96%), 6 genuine defects, 16 deliberate placeholder or type-level tests, 1 false alarm; below the
  30-hit floor. `no-unasserted-result`: 54 hits, 20 correct (37%), 34 false alarms, 0 genuine defects.
  Full report: [`ESLINT-PUBLIC-CORPUS-2026-12.md`](ESLINT-PUBLIC-CORPUS-2026-12.md).
- **Recommendation:** fix `no-unasserted-result` first (skip a test block that already asserts; ignore
  unused React hook calls) and re-run; treat `expect(true).toBe(false)` as a guard in
  `no-tautological-assertions`; decide whether type-level and placeholder tests take a marker under
  `error`; then re-run and decide on promotion.
- **Re-arguable:** yes. The labels are one reader's, in a public CSV so they can be argued with.

## D-015 · Fix `no-unasserted-result` first; keep both wave-2 rules at `warn` — 2026-12-25
- **Decided by:** Tim Downs Mullen, on a voice call (speech recognition may have misheard). Asked
  whether to fix the rule that raised 34 false alarms and keep both rules as warnings, he said yes.
- **Context:** D-014 recommended fixing the noisy rule before any promotion to `error`.
- **Decision:** `no-unasserted-result` is narrowed. It now skips a test block that has a runtime
  assertion, and skips React-style hook calls. Both rules stay at `warn`. No publish, no version bump.
- **Trade-off:** a dropped result in a test that asserts something else is no longer flagged.
- **Result on the D-014 hits:** 54 hits became 11. All 34 false alarms from the first labels are gone,
  and 9 of the 20 correct hits went with them (all deliberate; there were no real defects). See
  [`ESLINT-PUBLIC-CORPUS-2026-12.md`](ESLINT-PUBLIC-CORPUS-2026-12.md).
- **Not decided:** when, or whether, either rule moves to `error`.
- **Re-arguable:** yes.
