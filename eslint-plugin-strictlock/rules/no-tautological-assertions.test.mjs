/**
 * Tests for the no-tautological-assertions rule. Same harness as
 * no-smoke-only-assertions.test.mjs: ESLint's RuleTester bound to node:test.
 */
import test from 'node:test';

import { createRequire } from 'node:module';

import * as eslint from 'eslint';

import rule from './no-tautological-assertions.mjs';

// ESLint 8's classic RuleTester is eslintrc-style; its flat-config tester lives
// at eslint/use-at-your-own-risk. ESLint >= 9's RuleTester is flat-config.
const require = createRequire(import.meta.url);
const eslintMajor = Number(require('eslint/package.json').version.split('.')[0]);
const RuleTester =
  eslintMajor < 9
    ? require('eslint/use-at-your-own-risk').FlatRuleTester
    : eslint.RuleTester;

RuleTester.afterAll = (fn) => fn();
RuleTester.describe = (name, fn) => fn();
RuleTester.it = (name, fn) => test(name, fn);
RuleTester.itOnly = (name, fn) => test.only(name, fn);

const ruleTester = new RuleTester({
  languageOptions: { ecmaVersion: 2022, sourceType: 'module' },
});

const FN = 'example.test.ts';
const t = (body) => `it('x', async () => { ${body} });`;

ruleTester.run('no-tautological-assertions', rule, {
  valid: [
    // Real assertion: subject is a call result.
    { code: t(`expect(add(1, 2)).toBe(3);`), filename: FN },
    // Near-miss: identical text but with calls — two calls can differ.
    { code: t(`expect(next()).toBe(next());`), filename: FN },
    { code: t(`expect(await load()).toEqual(await load());`), filename: FN },
    { code: t(`expect(new Id()).toEqual(new Id());`), filename: FN },
    // Near-miss: float semantics — binary operator is not "pure".
    { code: t(`expect(0.1 + 0.2).not.toBe(0.3);`), filename: FN },
    { code: t(`expect(0.1 + 0.2).toBeCloseTo(0.3);`), filename: FN },
    // Near-miss: subject varies — parameter / let / call-initialised const.
    { code: `it.each([[1, 1]])('x', (a, b) => { expect(a).toBe(b); });`, filename: FN },
    { code: t(`let x = 5; x = f(); expect(x).toBe(5);`), filename: FN },
    { code: t(`const x = f(); expect(x).toBe(5);`), filename: FN },
    // Near-miss: function subject (toThrow) is not a constant.
    { code: t(`expect(() => run()).toThrow();`), filename: FN },
    // Near-miss: expect.assertions is not a matcher chain.
    { code: t(`expect.assertions(1); expect(f()).toBe(1);`), filename: FN },
    // Constant subject but the matcher argument is real input.
    { code: t(`expect(1).toBe(compute());`), filename: FN },
    // each-table bodies are analyzed: a real assertion stays clean.
    { code: `it.each([[1, 2]])('x', (a, b) => { expect(add(a, 1)).toBe(b); });`, filename: FN },
    // Not a test block: test.describe bodies are not analyzed.
    { code: `test.describe('s', () => { expect(1).toBe(1); });`, filename: FN },
    // Dynamic import is impure → identical text is not self-comparison.
    { code: t(`expect(import('./a.js')).toEqual(import('./a.js'));`), filename: FN },
    // A const array/object that is filled after its initializer is not a constant:
    // the common "collect problems, then assert none" idiom must stay clean.
    {
      code: t(`const violations = []; for (const r of rows) { if (bad(r)) violations.push(r); } expect(violations).toEqual([]);`),
      filename: FN,
    },
    {
      code: t(`const errors = []; page.on('pageerror', (e) => errors.push(e.message)); await run(); expect(errors).toEqual([]);`),
      filename: 'example.test.ts',
    },
    // ...also when the contents are changed by member assignment or by a function that receives it.
    { code: t(`const o = {}; o.a = load(); expect(o).toEqual({});`), filename: FN },
    { code: t(`const state = {}; fill(state); expect(state).toEqual({});`), filename: FN },
    // ...and when a closure captures it.
    { code: t(`const seen = []; const rec = () => { seen.push(1); }; await run(rec); expect(seen).toEqual([]);`), filename: FN },
    // Outside a test block → not analyzed.
    { code: `expect(1).toBe(1);`, filename: FN },
    // Not a test file → inert.
    { code: t(`expect(1).toBe(1);`), filename: 'helpers.ts' },
    // Marker escape hatch (default).
    {
      code: t(`/* TEST-CORRECTNESS: asserting the matcher library itself */ expect(NaN).toBe(NaN);`),
      filename: FN,
    },
    // Custom marker.
    {
      code: t(`// SELF-TEST: matcher sanity
        expect(1).toBe(1);`),
      filename: FN,
      options: [{ marker: 'SELF-TEST:' }],
    },
    // Baseline.
    {
      code: t(`expect(1).toBe(1);`),
      filename: 'legacy/weak.test.ts',
      options: [{ baseline: ['legacy/weak.test.ts'] }],
    },
  ],
  invalid: [
    // Self-comparison.
    { code: t(`expect(result).toBe(result);`), filename: FN, errors: [{ messageId: 'selfComparison' }] },
    {
      code: t(`expect(user.name).toEqual(user.name);`),
      filename: FN,
      errors: [{ messageId: 'selfComparison' }],
    },
    // Literal vs literal (even when they differ — still not about the code).
    { code: t(`expect(5).toBe(5);`), filename: FN, errors: [{ messageId: 'literalVsLiteral' }] },
    { code: t(`expect(1).toBe(2);`), filename: FN, errors: [{ messageId: 'literalVsLiteral' }] },
    {
      code: t(`expect([1, 2]).toEqual([1, 2]);`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    {
      code: t(`expect({ id: 1, tags: ['a'] }).toStrictEqual({ id: 1, tags: ['a'] });`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    // Constant subject, no-arg or constant-arg matcher.
    { code: t(`expect(true).toBe(true);`), filename: FN, errors: [{ messageId: 'literalVsLiteral' }] },
    { code: t(`expect(true).toBeTruthy();`), filename: FN, errors: [{ messageId: 'constantSubject' }] },
    { code: t(`expect(null).toBeNull();`), filename: FN, errors: [{ messageId: 'constantSubject' }] },
    { code: t(`expect('abc').toMatch(/b/);`), filename: FN, errors: [{ messageId: 'constantSubject' }] },
    { code: t(`expect(undefined).toBeUndefined();`), filename: FN, errors: [{ messageId: 'constantSubject' }] },
    // One const hop.
    {
      code: t(`const expected = { id: 1 }; expect(expected).toEqual({ id: 1 });`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    {
      code: t(`const x = 5; expect(x).toBe(5);`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    // A const array/object read only inside expect(...) is still a constant.
    {
      code: t(`const expected = []; expect(expected).toEqual([]);`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    {
      code: t(`const xs = [1, 2]; expect(xs).toEqual([1, 2]); expect(xs).not.toBe(null);`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }, { messageId: 'literalVsLiteral' }],
    },
    {
      code: t(`const a = [1]; expect(a).toEqual(a);`),
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    // each forms are analyzed.
    {
      code: `it.each([1, 2])('x', (n) => { expect(5).toBe(5); });`,
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }],
    },
    {
      code: "test.each`\n a\n ${1}\n`('x', ({ a }) => { expect(v).toBe(v); });",
      filename: FN,
      errors: [{ messageId: 'selfComparison' }],
    },
    {
      code: `it.concurrent.each([1])('x', (n) => { expect(true).toBeTruthy(); });`,
      filename: FN,
      errors: [{ messageId: 'constantSubject' }],
    },
    // Negated / resolves chains are reported (outcome is fixed either way).
    { code: t(`expect(x).not.toEqual(x);`), filename: FN, errors: [{ messageId: 'selfComparison' }] },
    // Negated chain still tautological.
    { code: t(`expect(1).not.toBe(2);`), filename: FN, errors: [{ messageId: 'literalVsLiteral' }] },
    // Member-form test block; two findings reported separately.
    {
      code: `test.only('x', () => { expect(2).toBe(2); expect(v).toBe(v); });`,
      filename: FN,
      errors: [{ messageId: 'literalVsLiteral' }, { messageId: 'selfComparison' }],
    },
    // A stale default marker does not justify when a custom one is configured.
    {
      code: t(`/* TEST-CORRECTNESS: stale */ expect(1).toBe(1);`),
      filename: FN,
      options: [{ marker: 'SELF-TEST:' }],
      errors: [{ messageId: 'literalVsLiteral' }],
    },
  ],
});
