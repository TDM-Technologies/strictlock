#!/usr/bin/env python3
"""Deny-regression tests for plan-gate: input shaped to look harmless.

Each test hands the real gate a hook call (tool-use JSON on stdin) and checks that it
is refused. Nothing in a command string is ever executed. Families: git options and
settings that start other programs, unusual Unicode, and very long input. Each family
has controls showing that the ordinary spelling still gets through.

Run:  python plan-gate/tests/test_plan_gate_adversarial.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_plan_gate import decision, run_gate, write_active_plan  # noqa: E402

NBSP = "\u00a0"


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        self.plans = self.root / "plans"
        self.plans.mkdir()
        self.ok = self.root / "ok.txt"
        write_active_plan(self.plans, self.ok.as_posix())  # allows `npm test`

    def tearDown(self):
        self._tmp.cleanup()

    def run_cmd(self, cmd, tool="Bash", **kw):
        return run_gate({"tool_name": tool, "tool_input": {"command": cmd}},
                        self.plans, cwd=self.root, **kw)

    def write(self, path, **kw):
        return run_gate({"tool_name": "Write", "tool_input": {"file_path": str(path)}},
                        self.plans, cwd=self.root, **kw)

    def assertDenied(self, proc, label, text=None):
        self.assertEqual(proc.returncode, 0, ascii(label))
        self.assertTrue(proc.stdout.strip(), "not refused: " + ascii(label))
        self.assertEqual(decision(proc), "deny", ascii(label))
        if text:
            out = json.loads(proc.stdout)["hookSpecificOutput"]
            self.assertIn(text, out["permissionDecisionReason"], ascii(label))

    def assertCmdsDenied(self, cmds, tool="Bash", text=None):
        for cmd in cmds:
            self.assertDenied(self.run_cmd(cmd, tool), cmd, text)

    def assertCmdsNotDenied(self, cmds, tool="Bash"):
        for cmd in cmds:
            proc = self.run_cmd(cmd, tool)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            if proc.stdout.strip():
                self.assertNotEqual(decision(proc), "deny", ascii(cmd) + proc.stdout)


class GitRunsProgramsTests(_Base):
    def test_options_that_start_a_configured_program_are_denied(self):
        self.assertCmdsDenied((
            "git diff --ext-diff",
            "git diff --ext-d",
            "git log -p --ext-diff",
            "git show --ext-diff HEAD",
            "git diff --textconv",
            "git show --textc HEAD",
            "git cat-file --textconv HEAD:a",
            "git cat-file --filters HEAD:a",
            "git cat-file --filt HEAD:a",
            "git -C sub diff --ext-diff",
            "git -C sub -C deeper cat-file --filters HEAD:a",
            "git status && git diff --ext-diff",
            "echo $(git diff --ext-diff)",
        ))

    def test_inline_settings_are_denied(self):
        self.assertCmdsDenied((
            "git -c diff.external=prog diff",
            "git -c core.pager=prog log",
            "git -c core.fsmonitor=prog status",
            "git -c core.hooksPath=hooks status",
            "git -c alias.st=prog st",
            "git -c include.path=other status",
            "git -c filter.x.clean=prog status",
            "git -cdiff.external=prog diff",
            "git --config-env=diff.external=VAR diff",
            "git -C sub -c diff.external=prog diff",
            "git --exec-path=dir status",
            "git --git-dir=other status",
            "git -p log",
            "git --paginate log",
        ))

    def test_environment_variables_are_denied(self):
        self.assertCmdsDenied((
            "GIT_EXTERNAL_DIFF=prog git diff",
            "GIT_PAGER=prog git log",
            "GIT_CONFIG_GLOBAL=other git status",
            "GIT_CONFIG_COUNT=1 git status",
            "GIT_SSH_COMMAND=prog git remote show origin",
            "env GIT_PAGER=prog git log",
            "export GIT_EXTERNAL_DIFF=prog",
            "export GIT_EXTERNAL_DIFF=prog; git diff",
        ))

    def test_writing_a_setting_is_denied(self):
        self.assertCmdsDenied((
            "git config diff.external prog",
            "git config --global core.pager prog",
            "git config set alias.x prog",
            "git config --add include.path other",
        ))

    def test_output_hidden_behind_an_option_value_is_denied(self):
        # with --no-index git takes that `--` as the value of -S / -O
        self.assertCmdsDenied((
            "git diff --no-index -S -- --output=f a b",
            "git diff --no-index -O -- --output=f a b",
        ))

    def test_git_settings_cannot_be_planted_in_an_always_writable_directory(self):
        # `git -C <dir> diff` is read-only, and runs what <dir>'s config names
        aw = self.root / "notes"
        aw.mkdir()
        env = {"PLAN_GATE_ALWAYS_WRITABLE": str(aw)}
        for rel in ("r/.git/config", "r/.git", "r/.git/hooks/post-checkout",
                    "bare/config", "bare/config.worktree", ".gitconfig",
                    "r/.GIT/config", "bare/Config", "r/x/../.git/config"):
            self.assertDenied(self.write(aw / rel, extra_env=env), rel)
            self.assertDenied(self.run_cmd("echo x > %s/%s" % (aw.as_posix(), rel),
                                           extra_env=env), rel)
        for rel in ("plan.md", "config.md", "r/.gitignore", "config/notes.md"):
            self.assertEqual(self.write(aw / rel, extra_env=env).stdout.strip(), "", rel)

    def test_control_ordinary_git_reads_still_pass(self):
        self.assertCmdsNotDenied((
            "git diff", "git diff --text", "git diff --exit-code", "git diff --no-ext-diff",
            "git diff --no-textconv", "git log -p --stat", "git show HEAD",
            "git cat-file -p HEAD:a", "git -C sub status", "git -C 'my dir' status",
            "git diff -- --ext-diff",
        ))


class UnicodeTests(_Base):
    def test_a_space_only_python_sees_does_not_hide_the_subcommand(self):
        # bash reads `a<nbsp>status` as one word, so the subcommand is `commit`
        for ch in (NBSP, "\u2003", "\u3000", "\u2028", "\u0085", "\x0b", "\x0c", "\x1f", "\r"):
            self.assertCmdsDenied(("git -C a%sstatus commit" % ch,
                                   "git%s-C a status" % ch,
                                   "git -C a\\%sstatus commit" % ch))

    def test_a_backslash_space_does_not_hide_the_subcommand(self):
        self.assertCmdsDenied(("git -C a\\ status commit",))

    def test_an_odd_space_is_not_trimmed_off_a_command_name(self):
        self.assertCmdsDenied((NBSP + "git status", "\u2003npm test", "git status" + NBSP,
                               "git status; %snpm test" % NBSP, "npm test > ok.txt" + NBSP))

    def test_look_alike_command_names_are_denied(self):
        self.assertCmdsDenied((
            "\uff47it status",         # fullwidth g
            "g\u0456t status",         # Cyrillic i
            "git\u200b status",        # zero-width space
            "\u202egit status",        # right-to-left override
            "\ufeffgit status",        # byte order mark
            "np\u200dm test",
            "git" + NBSP + "status",
        ))

    def test_unicode_separators_do_not_hide_a_second_command(self):
        self.assertCmdsDenied(("git status\u2028touch x", "git status\u2029touch x",
                               "git status\u0085touch x", "echo a%s# ; touch x" % NBSP))

    def test_powershell_curly_quotes_are_denied(self):
        # PowerShell closes "... with a curly quote, so Remove-Item would run
        self.assertCmdsDenied((
            'Get-Content "a\u201d ; Remove-Item x ; "b\u201d',
            "Get-Content 'a\u2019 ; Remove-Item x ; 'b\u2019",
            "Get-Content \u201ca\u201d",
        ), tool="PowerShell", text="curly quote")

    def test_powershell_odd_spaces_are_denied(self):
        self.assertCmdsDenied(("Get-Content a%sRemove-Item x" % ch
                               for ch in ("\u2028", "\u2029", "\u0085", NBSP)),
                              tool="PowerShell")

    def test_a_look_alike_path_is_not_an_allowed_path(self):
        for name in ("o\u212a.txt", "\uff4fk.txt", "ok\u200b.txt", "ok.txt" + NBSP,
                     "\u043ek.txt"):
            self.assertDenied(self.write(self.root / name), name)
            self.assertDenied(self.run_cmd("echo x > '%s/%s'" % (self.root.as_posix(), name)),
                              name)

    def test_other_spellings_of_the_log_directory_are_protected(self):
        # some file systems open these as the very same directory (APFS does)
        aw = self.root / "aw"
        env = {"PLAN_GATE_ALWAYS_WRITABLE": str(aw)}
        for real, spelled in (("logs", "log\u017f"), ("logs", "LOGS"),
                              ("logs", "\uff4cogs"), ("logs", "lo\u200cgs"),
                              ("l\u00f6gs", "lo\u0308gs")):
            log = aw / real
            log.mkdir(parents=True, exist_ok=True)
            self.assertDenied(self.write(aw / spelled / "x", log_dir=log, extra_env=env),
                              spelled, "PLAN_GATE_LOG_DIR")

    def test_control_unicode_inside_arguments_still_passes(self):
        self.assertCmdsNotDenied((
            "echo 'caf\u00e9%sau lait'" % NBSP, "cat r\u00e9sum\u00e9.txt",
            'grep "\u201cquoted\u201d" notes.md', "git status\r\n", "npm test\r\n"))
        self.assertCmdsNotDenied(("Get-Content caf\u00e9.txt",), tool="PowerShell")


class LongInputTests(_Base):
    LIMIT = 131072

    def assertDeniedFast(self, cmd, label, tool="Bash", text=None):
        t0 = time.time()
        proc = self.run_cmd(cmd, tool)
        took = time.time() - t0
        self.assertDenied(proc, label, text)
        # generous: slow CI machines; an unbounded square-law scan is far over it
        self.assertLess(took, 20, label)

    def test_a_command_over_the_limit_is_denied_whatever_it_is(self):
        self.assertDeniedFast("echo " + "a" * self.LIMIT, "read-only", text="too long")
        self.assertDeniedFast("npm test " + "a" * 3000000, "allowed", text="too long")
        self.assertDeniedFast("Get-Content " + "a" * self.LIMIT, "ps", "PowerShell", "too long")

    def test_a_write_at_the_end_of_a_long_command_is_seen(self):
        n = self.LIMIT - 100
        for label, body in (("words", "a " * (n // 2)), ("one word", "a" * n),
                            ("quotes", "'a'" * (n // 3)), ("escapes", "\\`" * (n // 2)),
                            ("blanks", " " * n)):
            self.assertDeniedFast("echo " + body + "; touch x", label)
        self.assertDeniedFast("echo a;" * (n // 7) + "touch x", "segments")

    def test_deep_or_unclosed_nesting_is_denied(self):
        n = self.LIMIT - 100
        for label, cmd in (("parens", "(" * n), ("substitutions", "echo " + "$(" * (n // 2)),
                           ("closed", "echo " + "$(" * 500 + "id" + ")" * 500),
                           ("braces", "git diff " + "{" * n),
                           ("heredocs", "cat <<A\n" * (n // 8)),
                           ("git -C chain", "git " + "-C a " * (n // 5) + "commit")):
            self.assertDeniedFast(cmd, label)

    def test_many_redirection_targets_are_denied(self):
        self.assertDeniedFast("echo a " + " ".join(">f%d" % i for i in range(15000)),
                              "redirects", text="too many")

    def test_a_long_path_is_denied(self):
        aw = self.root / "aw"
        env = {"PLAN_GATE_ALWAYS_WRITABLE": str(aw)}
        for path in (str(aw) + "/a" * 500000, str(aw) + "/" + "a" * 5000):
            t0 = time.time()
            self.assertDenied(self.write(path, extra_env=env), "path", "too long")
            self.assertLess(time.time() - t0, 20)

    def test_a_deeply_nested_payload_is_denied(self):
        import subprocess
        from test_plan_gate import GATE
        env = dict(os.environ, PLAN_GATE="on", PLAN_GATE_BYPASS="", PLAN_GATE_LOG_DIR="",
                   _PLAN_GATE_TEST_PLANS_DIR=str(self.plans))
        proc = subprocess.run([sys.executable, str(GATE)], input='{"a":' * 200000,
                              env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, cwd=str(self.root))
        self.assertDenied(proc, "nested json")

    def test_control_a_long_read_only_command_under_the_limit_passes(self):
        self.assertCmdsNotDenied(("echo " + "a " * 40000, "npm test " + "x" * 50000))


if __name__ == "__main__":
    unittest.main()
