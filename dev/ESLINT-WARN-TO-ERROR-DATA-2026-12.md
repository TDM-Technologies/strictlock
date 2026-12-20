# ESLint warn-to-error data run (2026-12-20)

Question: should `no-tautological-assertions` and `no-unasserted-result` move from `warn` to `error`
in `recommended`? Direction from Tim (2026-12-20): keep both at `warn`, gather data first. Nothing
was published and no version was bumped. Re-arguable.

## Result

| Rule | Hits | Real | False positive | Precision | Meets the bar (30+ hits, 90%+)? |
|---|---|---|---|---|---|
| `no-tautological-assertions` | 1 (2 with the e2e files) | 0 | 1 (2) | 0% (0 of 1) | No: too few hits, and the hits found are false positives |
| `no-unasserted-result` | 0 | 0 | 0 | not measurable | No: no data |

**Recommendation.** Keep both at `warn`. Fix the false-positive pattern in `no-tautological-assertions`
first (below). After that fix the run would show zero hits from either rule, so this corpus cannot
decide promotion; it needs more, and noisier, suites. The low count also means promotion would cost
these four suites almost nothing, which is a fact about the suites, not evidence that the rules are
precise.

## What was run

- **Suites (4):** the HIPAAPath app, DarkDesolution, nnly-messages, and the plugin's own tests.
  163 test files linted: 136 + 17 + 5 + 5. Roughly 1,800 `it`/`test` lines and 4,300 `expect(` calls.
  nnly-messages has no `expect(` calls (it appears to use an assert style), so the
  `expect`-based parts of the rules had nothing to read there.
- **Method:** test files only were copied to a scratch folder (source repos untouched, read-only),
  then linted with ESLint 9.39 using the plugin as it stands on `main` (0.2.0), only these two
  rules, both at `warn`, no `baseline`, TypeScript files parsed with the typescript-eslint parser.
- **Positive control:** a synthetic file with one tautology and one dropped result fired both rules
  in `.ts`, `.tsx` and `.mjs`, so a low count is not a broken setup.
- **Markers:** 56 `TEST-CORRECTNESS:` markers exist across the suites. A second run with the marker
  string changed so none matched gave the same hits, so markers are not hiding hits from these two
  rules.
- **Supplementary run:** the rules skip `*.spec.*` files by design. HIPAAPath has 8 (Playwright
  end-to-end). They were copied under a `.test` name and linted once to see what they would give:
  one more hit, same pattern as below.
- **Labeling:** by the main model alone, no cheaper model, no HIPAAPath text sent anywhere else.

## The false-positive pattern

Both hits are the same shape:

```ts
const violations: string[] = [];
// ...a loop or an event callback calls violations.push(...)
expect(violations).toEqual([]);
```

The rule follows a `const` to its initializer. For an array or object literal it treats the
variable as a constant, but the contents change later, so the assertion does depend on the code under
test. This is the common "collect problems, then assert none" idiom, so it will recur in any suite.

Likely fix (small): follow the `const` hop only for a primitive literal. For an array or object, follow
it only when the variable has no other use (no `.push`, no member assignment, not captured by a
callback). A test for the idiom should go with it.

## Limits of this data

- Two hits is a small sample, and both are from one codebase's style.
- These suites are mostly clean already; one of them is where the guard idea came from.
- `no-unasserted-result` produced no hits, so its precision is unknown, not good.
- Assert-style files (nnly-messages) exercise only part of the rules.

## Next steps (not started)

1. ~~Fix the mutated-collection false positive and add the idiom to the rule's tests.~~ **Done
   2026-12-20** on branch `fix/tautological-mutated-const` (commit `e0c7434`, own PR, not yet merged
   when this was written): a `const` array or object is followed only while it is read nowhere but
   inside `expect(...)`. Five new "stays clean" tests fail on the old rule and pass on the new one,
   three "still flagged" tests pass on both. Re-run of the four suites plus the e2e files: 0 hits from
   both rules, nothing new; the synthetic control still fires. Rules stay at `warn`, no version bump.
2. Build a larger corpus (on hold as of 2026-12-20; revisit when usage allows) before deciding on `error`: more local suites if any exist (none found with
   `*.test.*` files beyond these four), or public repositories' test files. Fetching public code
   needs Tim's go-ahead.
3. Re-run with the same method and the same threshold, then record the outcome as a new decision.

Raw hit table and ESLint output stay out of this repository: StrictLock is public, and the suites
include private code.
