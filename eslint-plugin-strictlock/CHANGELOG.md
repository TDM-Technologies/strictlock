# Changelog

## 0.2.1

Fewer false alarms from the two rules added in 0.2.0. Both stay at `warn` in `recommended`, and no
options changed.

- **`no-tautological-assertions`** no longer flags a `const` array or object that something else in the
  test uses, such as a list filled with `.push()` and then checked. A `const` that only `expect(...)`
  reads is still flagged. (#30)
- **`no-unasserted-result`** now skips a test block that has a runtime assertion (`expect(x).…`,
  `assert`), and skips React-style hook calls (`useState`, `trpc.useUtils`). `expectTypeOf` does not
  count as a runtime assertion. The cost: a dropped result in a test that asserts something else is no
  longer flagged. (#36)

On the 1,685 test files of ten public projects, compared with 0.2.0:

| Rule | Hits | False alarms |
|---|---|---|
| `no-tautological-assertions` | 978 to 23 | 956 to 1 |
| `no-unasserted-result` | 54 to 11 | 34 to 0 |

The second rule's fix was written from these same projects, so its numbers do not show how accurate
it is on other code. Method and every hit:
[the report](https://github.com/TDM-Technologies/strictlock/blob/main/dev/ESLINT-PUBLIC-CORPUS-2026-12.md).

## 0.2.0 (2026-10-18)

- New rules `no-tautological-assertions` and `no-unasserted-result`, both `warn` in `recommended`.
- New CommonJS entry, so the legacy `.eslintrc` config works on ESLint 8.

## 0.1.1 (2026-07-05)

- Author details updated.

## 0.1.0 (2026-06-25)

- First release, with `no-smoke-only-assertions`.
