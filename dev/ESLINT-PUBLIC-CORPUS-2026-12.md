# ESLint warn-to-error: public-corpus data run (2026-12-20)

Follow-up to [`ESLINT-WARN-TO-ERROR-DATA-2026-12.md`](ESLINT-WARN-TO-ERROR-DATA-2026-12.md), whose
four local suites gave too few hits to decide. Question unchanged: are `no-tautological-assertions`
and `no-unasserted-result` accurate enough to move from `warn` to `error` in `recommended`? Bar from
that report: at least 30 hits and at least 90% precision, per rule. Both rules stay at `warn`
(D-012); nothing was published and no version was bumped.

## Result in plain English

- **`no-tautological-assertions`: accurate, a bit short of the hit count.** 23 hits, 22 of them
  correct (96%), 1 false alarm. It misses the 30-hit floor by 7. Only 6 of the 23 are tests that
  genuinely cannot fail; 16 are deliberate (placeholder tests and type-level tests, where the
  compiler is the real check). Under `error`, those 16 would each need a justification marker.
- **`no-unasserted-result`: not ready.** 54 hits, only 20 correct (37%), 34 false alarms (63%). None
  of the 54 was a genuine defect. Fix the rule first (below), then re-run.

| Rule | Hits | Real defect | Real, intentional | False alarm | Rule correct | Meets the bar? |
|---|---|---|---|---|---|---|
| `no-tautological-assertions` | 23 (in 18 test blocks) | 6 | 16 | 1 | 22 of 23 (96%) | Precision yes; hit count no (23 of 30) |
| `no-unasserted-result` | 54 | 0 | 20 | 34 | 20 of 54 (37%) | No |

**Labels.** *Real defect*: the test can never fail. *Real, intentional*: the rule is right that
nothing meaningful is checked when the test runs, but the author did it on purpose (a placeholder, a
type-level test, a no-throw test). *False alarm*: the finding is wrong or misleading. "Rule correct"
is real defect plus real, intentional.

## What was run

- **Projects (10, public, pinned by commit):** zod `a68a1ae`, zustand `e76346b`, TanStack/query
  `40991b1`, tRPC `cc24408`, Redux Toolkit `88feffb`, SWR `8148ef0`, Hono `d21b2d8`, MSW `c946b42`,
  commander.js `6d7d114`, Docusaurus `4d1c82a`. 1,685 test files, 0 parse failures.
- **Swap:** immer and react-router were first picked but name their tests `__tests__/...` and
  `*-test.*`, which the rules skip by design (they only read `*.test.*` files). Replaced by
  commander.js and Docusaurus. Not counted.
- **Fetch:** shallow, sparse checkout of test files only (about 21 MB). Nothing installed, nothing
  executed.
- **Rules:** the plugin as on `main` at `84bbb43` (includes the mutated-const fix from PR #30), only
  these two rules, both `warn`, no baseline, default marker, TypeScript parsed with
  typescript-eslint. `*.spec.*` files were not linted (the rules skip them).
- **Labeling:** every one of the 77 hits was read and labeled by the main model, no cheaper model.
- **Hit table:** [`ESLINT-PUBLIC-CORPUS-2026-12-hits.csv`](ESLINT-PUBLIC-CORPUS-2026-12-hits.csv)
  (project, file, line, rule, label, reason). Public code only.

Hits per project: Hono 18, tRPC 18, Redux Toolkit 22, zod 8, commander.js 4, zustand 3, Docusaurus
2, MSW 1, TanStack/query 1, SWR 0.

## `no-tautological-assertions`: what the 23 were

- **6 real defects.** Five compare a value with itself (`expect(val).toEqual(val)`, where `val` was
  just computed), so they pass no matter what the code does. One asserts an array stays empty that
  was never connected to anything that could fill it.
- **16 real, intentional.** 4 placeholder tests asserting a constant (`expect(true).toBe(true)`).
  12 type-level tests, where the TypeScript compiler is the check and the runtime assertion is
  decoration (for example `const x: Type = 'A'; expect(x).toBe('A')`). Both are the marker's job
  (`// TEST-CORRECTNESS: <reason>`), but under `error` every one needs it.
- **1 false alarm.** `expect(true).toBe(false)` placed after a call that should throw. It is a
  fail-if-reached guard, which can only fail, so it cannot hide a bug.

The false-alarm pattern from the first report (a `const` array filled later) did not appear: the fix
from PR #30 holds on 1,685 files.

## `no-unasserted-result`: what the 54 were

- **34 false alarms, two patterns.**
  - **23 side-effect calls.** `const store = configureStore(...)`, `const p = dispatch(...)`,
    `const app = new Hono(clone)`, a builder chain `const cmd = program.command(...).action(fn)`. The
    returned value is unused because the call is the action; the test asserts its effect elsewhere
    (a mock, the store, the argument).
  - **11 leftover or incidental variables.** React hook state that is never read
    (`const [a, setA] = useState(...)`), `const utils = trpc.useUtils()`, and unused setup values. Dead
    code, but not a dropped test result.
- **20 real, intentional.** Type-level tests (`// @ts-expect-error` followed by an unused call; a
  router built only for its types) and no-throw tests with no `expect`.
- **0 real defects.** No test was found whose important result was dropped while nothing else
  checked it.

**All 34 false alarms sit in a test block that also contains an assertion** (found by a rough text
search over the block, not by the rule's parser). The rule's message says the test "checked nothing
about" the value; in those blocks that is untrue.

## Limits

- Ten projects, mostly TypeScript libraries with a type-level testing habit. Application test
  suites may look different.
- 23 tautology hits fall in 18 test blocks (one block can report several hits), so the independent
  sample is smaller than the count.
- One labeler. The CSV is there so the labels can be re-argued.
- Nothing here measures how many weak tests the rules miss, only how right they are when they speak.

## Recommended next steps (not started; Tim's call)

1. **`no-unasserted-result`: skip a hit when its test block already has a runtime assertion
   (`expect(...)`, `assert...`), and ignore unused React hook calls.** On this data that should remove the 34
   false alarms; it may also drop some type-level hits that happen to share a block with another
   assertion, which the re-run will show. Then re-run on the same ten projects.
2. **`no-tautological-assertions`: treat `expect(true).toBe(false)` (and `expect(false).toBe(true)`) as a
   fail-if-reached guard, not a tautology.**
3. **Decide the policy for type-level and placeholder tests.** If `error` plus a marker is acceptable
   for them, `no-tautological-assertions` is already accurate enough; it only needs more hits to
   clear the 30 floor (a few more projects). If those tests should pass silently, the rule needs a
   narrow type-level exception first.
4. Re-run with the same method and thresholds, then record the outcome as a new decision.

## Re-run after the fix (2026-12-25, D-015)

`no-unasserted-result` now skips a test block that has a runtime assertion, and skips React-style
hook calls. The sections above describe the rule before that change. Old and new rule were run on the
24 files that held the 54 hits, at the same pinned commits. The change only removes findings, so no
other file can gain one. The old rule reproduced all 54; the new rule reports 11, none of them new.

| Labels | False alarms removed | Correct hits removed | Hits left, correct |
|---|---|---|---|
| First pass | 34 of 34 | 9 of 20 | 11 of 11 |
| Second pass | 34 of 35 (hit 36 stays) | 9 of 19 | 10 of 11 |

The 9 correct hits removed are hits 62 to 69 and 75. All were labeled intentional.

This is not a fresh test of accuracy: the fix was designed from these same hits, and 11 hits is under
the 30-hit floor. A promotion decision needs projects the fix has not seen.

## Re-test before the next release (2026-12-28)

All 1,685 files were linted again at the same ten commits, with three versions of the plugin: the one
on npm (0.2.0), `main` as it was for the December 20 run (`84bbb43`), and `main` now (`3d7ae6c`). Same
rules, both `warn`. ESLint 9.39.5, typescript-eslint parser 8.76.0, 0 parse failures. Nothing from the
projects was installed or run. The December 20 version gave the same 77 hits as the table above.

"Correct" is a real defect or a deliberate one, as defined under **Labels**. First-pass labels:

| Rule | Version | Hits | Correct | of which real defects | False alarms |
|---|---|---|---|---|---|
| `no-tautological-assertions` | npm 0.2.0 | 978 | 22 (2%) | 6 | 956 |
| `no-tautological-assertions` | `main`, December 20 | 23 | 22 (96%) | 6 | 1 |
| `no-tautological-assertions` | `main` now | 23 | 22 (96%) | 6 | 1 |
| `no-unasserted-result` | npm 0.2.0 | 54 | 20 (37%) | 0 | 34 |
| `no-unasserted-result` | `main`, December 20 | 54 | 20 (37%) | 0 | 34 |
| `no-unasserted-result` | `main` now | 11 | 11 (100%) | 0 | 0 |

With the second-pass labels, `no-unasserted-result` goes from 19 of 54 correct to 10 of 11; the
split is hit 36. The first rule's numbers are the same in both passes.

- **Real defects missed: none.** All 6 are still reported.
- **Correct hits no longer reported: 9**, all from `no-unasserted-result` and all labeled deliberate
  (hits 62 to 69 and 75).
- **New hits on `main`: none**, so there was nothing new to label.

**The December 20 run already had the PR #30 fix in it.** Its 22 of 23 describes `main`, not the
package on npm. The published 0.2.0 also reports 955 checks on a `const` array or object that the
test fills or hands to other code first, in 169 files. All 955 are false alarms. For 938, a script
found the test changing the value directly (such as `.push()`) before the check; the other 17 were
read by hand.

**This is not a test of PR #36 on unseen code.** PR #36 was written from these projects' false alarms,
so its 11 of 11 shows that it fixed those cases, not how accurate it is elsewhere. PR #30 was written
from a different set of projects, before this one was picked, so its result here is a fairer test.

**Is `no-tautological-assertions` ready for `error`? Not yet.** It passes the 90% accuracy bar and is
still 7 hits short of the 30-hit bar (D-012). Of its 23 hits, 16 are deliberate tests that would each
need a marker comment under `error`, and the `expect(true).toBe(false)` guard is still reported.
`no-unasserted-result` needs projects its fix has not seen. Both stay at `warn`.

Every hit, by version: [`ESLINT-PUBLIC-CORPUS-2026-12-rerun-hits.csv`](ESLINT-PUBLIC-CORPUS-2026-12-rerun-hits.csv).
