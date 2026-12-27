# Compliance mapping

**How StrictLock's gates emit audit evidence — and which recognized control each
mechanism maps to.**

This is the suite-wide expansion of [`plan-gate/paper.md`](plan-gate/paper.md) §6. It
covers the shipped modules — [`plan-gate`](plan-gate/),
[`commit-msg-gate`](commit-msg-gate/), [`memory-cap`](memory-cap/),
[`externalized-memory`](externalized-memory/), the generated-sink integrity gates
([`generated-sink-commit-gate`](generated-sink-commit-gate/) /
[`generated-sink-prepush-gate`](generated-sink-prepush-gate/)), the concurrency family
([`scope-lease`](scope-lease/), [`sink-resolver`](sink-resolver/),
[`liveness-scan`](liveness-scan/)), and
[`test-protection-guard`](test-protection-guard/) (rows A–M below; the
[`eslint-plugin-strictlock`](eslint-plugin-strictlock/) sibling appears in row M as its
preventive complement) — and maps each gate
mechanism to the control it evidences and to what an auditor can actually **trace**.

## Read this first: what this document is, and is not

This is a **mapping, not a certification.** It shows where audit evidence already lives
in mechanisms that ship in this repo — it does not assert that any framework's
requirements are met, that controls are operating effectively, or that a real
compliance program exists for your deployment. The real compliance framework (control
narratives, scope, period-of-time evidence, an auditor's opinion) is a separate
artifact, maintained separately, and nothing here substitutes for it.

The claim is narrow and load-bearing, and it is the one the paper makes:

> **You do not build these controls to pass an audit; you build them to keep the agent
> safe, and the audit evidence is what they emit while doing that job.**

Every control below maps to a mechanism that **really exists in a shipped module** — no
invented controls, no aspirational rows. Where a mechanism only *detects* rather than
*prevents*, or only *supports* a control rather than satisfying it, this document says
so. Overclaiming compliance is itself a fail-open posture; this document fails closed.

A note on framework citations: the control identifiers (SOC 2 Trust Services Criteria
`CC6`–`CC9`, ISO 9001 clause numbers, ISO/IEC 42001) name *where the evidence is
relevant*. They are pointers into the published criteria, not a statement that the
criterion is satisfied. An auditor decides that — these mechanisms give them something
concrete to look at.

## How to read the mapping

Each row answers three questions:

1. **Mechanism** — what the gate actually does, and which shipped module it lives in.
2. **Evidence it emits** — the artifact the mechanism produces as it does its job, where
   the relevant logging is switched on (for plan-gate, `PLAN_GATE_LOG_DIR`; logging is opt-in).
3. **What an auditor can trace** — the concrete path from an observed event back to its
   authorization, which is what most controls are really asking you to demonstrate.

The mappings are framed against **your agent harness** generically. The modules are
built and worked-through against [Claude Code](https://docs.claude.com/en/docs/claude-code)'s
`PreToolUse` / `commit-msg` hook conventions as the concrete example, but the mechanism
is harness-agnostic — adapt the stdin/stdout JSON contract (or the git-hook shape) to
whatever runtime you point your agents at, and the same evidence falls out. Claude Code
is the worked example, not the only supported target.

---

## The mapping

### A. Exact-path, enumerated-command authorization → SOC 2 CC6 (logical access / least privilege)

**Mechanism** ([`plan-gate`](plan-gate/)). Before an agent edits a file or runs a
command, a pre-action hook reads the single active plan and decides allow/deny. An
`Edit`/`Write` target must *exactly* match an `allowed_paths` entry (compared on resolved
paths — symlinks followed; case-sensitive except on a case-insensitive file system) — a directory entry
authorizes **nothing** inside it; each file is enumerated. A `Bash`/`PowerShell` command
must *start with* an `allowed_commands` prefix (or be a known read-only command). A `Bash`
command is split into segments (`&&`, `||`, `;`, `|`, a lone `&`, newlines, and the bodies of
`$(...)`, backticks and `<(...)`) and *each segment* must independently match, so a compound
command is only as authorized as its least-authorized segment; a redirection that writes
(`>`, `>>`, `2>`, ...) is a file write gated like `Edit`/`Write`, and a command the gate cannot
confidently parse is denied. A script such as `python3 atomic-write.py STATE.md` (and any writer
script you list) is checked as a write to its target, like a `>` redirect; only one target per
script is checked. MCP tools listed in `PLAN_GATE_MCP_WRITE_TOOLS` with an argument spec have each
path checked like an Edit/Write target, a bare entry is denied, and an unlisted MCP tool gets no
decision from plan-gate (the harness's own prompt applies); only the arguments you name are
checked. `PowerShell` commands are checked segment by segment like Bash: each segment must be
read-only or start with an allowed entry, and parentheses, script blocks, backticks and
redirections, and file-writing cmdlets, are denied. The envelope is
scoped per unit of work, then retired. This is least privilege by construction: the agent can
touch only what the active plan names, scoped to the session, bounded by enumerated paths and
command prefixes (a plan takes effect only after approval; see row C).

**Evidence it emits.** A per-plan record of exactly which files and commands each agent
was permitted to use, for one specific unit of work, with explicit start and retirement.
Authorization is a structured artifact, not a standing grant nobody reviews.

**What an auditor can trace.** For any change the agent made, *which named files and
commands were authorized, by which plan, for which unit of work* — and confirmation that
the grant was scoped and then retired rather than left standing. Over-broad grants surface
as warnings (a listed directory authorizes nothing and the gate says so), so the absence
of silent wildcard access is itself observable.

**Maps to:** **SOC 2 CC6** (logical access controls / least privilege). Relevant also to
**ISO/IEC 42001** (controlled operation of the AI system).

### B. Append-only decision log → SOC 2 CC7 (system monitoring / security logging)

**Mechanism** ([`plan-gate`](plan-gate/)). When a decision-log directory is configured
(`PLAN_GATE_LOG_DIR`), the gate appends every decision it makes on a gated surface — allow, deny, and `defer` (a call it
leaves to the harness's own permission flow) — with timestamp, target, command, decision class, and the governing plan
(`PLAN_GATE_LOG_DECISIONS=deny` opts down to denials plus emergency-bypass rows; `allow` is written only when the active plan
approved the call). Each row
is hash-chained to the previous one and a bundled verifier (`plan-gate.py verify-log`)
re-proves the chain; the gate refuses to authorize gated file-writes into its own log
directory, no matter what a plan enumerates. The log is written by the gate as it decides, and it is
opt-in: with no log directory set, no record is kept. Durability of that record across stateless
sessions is what [`externalized-memory`](externalized-memory/) provides for the surrounding
state (see row E): decisions stop being ephemeral chat and become an on-disk trace.

**Evidence it emits.** A continuous, append-only monitoring trail of authorized activity and
policy-violation *attempts* — every time the envelope let an action through, and every time
the agent tried to step outside it and was stopped. Because allows are recorded too, a quiet
log is distinguishable from a disabled control: the trail is positive evidence the gate was
in the loop for every gated action, which is what operating-effectiveness testing asks for.

**What an auditor can trace.** A timeline of authorized and attempted-unauthorized actions:
*what was attempted, when, against what target, under which plan, and whether it was allowed
or denied* — plus, via the hash chain, whether the record itself has been altered since it
was written.

> **Honest scope.** The chain makes edits and deletions *within* the record detectable; it is
> integrity-without-secret, not armor. A host-level adversary can still truncate the tail or
> re-forge the file wholesale — off-host shipping or externally anchoring the latest row hash
> is a deployment control where that threat matters. And decisions made while the gate is
> disabled (`PLAN_GATE` off) are, by definition, not witnessed.

### C. PLAN → CONFIRM → EXECUTE + staging review → SOC 2 CC8 / ISO 9001 §8.5

**Mechanism** ([`plan-gate`](plan-gate/), with [`commit-msg-gate`](commit-msg-gate/) at
the version-control boundary). No gated action runs unless the active plan lists it. The
intended workflow is: the agent **proposes** a plan (PLAN); a human reads it and approves an
envelope of specific files and commands (CONFIRM); the agent may act on confirmed items and
*only* confirmed items (EXECUTE). With a log directory set, a plan takes effect only after
someone runs `plan-gate.py approve` on its exact bytes. The decision log records who
(self-declared OS and git identity), when, and the plan's sha256, in a hash chain that shows
whether that record was later changed. That's tamper-evident, not authentication.
plan-gate blocks the direct ways a gated agent could run `approve` itself, but a plan that lets
the agent run code it can change can be used to approve another plan. Without
`PLAN_GATE_LOG_DIR`, `status: active` alone activates a plan, so approval is then a convention.
The latest approval per plan name wins, and rotating or truncating the log voids every
approval. The earliest form of the control
staged all agent output to a review directory before it merged — *nothing the agent
produces reaches the real system unreviewed.* [`commit-msg-gate`](commit-msg-gate/) closes
the loop at commit time: a `commit-msg` git hook rejects any commit that does not either
name a plan (a `plan: <slug>` line in the message body) or carry an approved ceremony prefix
(`chore:`/`docs:`/`ci:`/`build:`), so the version-control history itself names the plan behind
each functional change. With the opt-in `COMMIT_MSG_GATE_PLANS_DIR`, the slug must also resolve
to a plan file (`<slug>.md`) in your plans directory (its `status` is not inspected), and the
gate fails closed if that directory is unreadable. It is a local hook, so `--no-verify` skips
it; the module's `examples/` include a CI job (one adopters add to their own workflow) that
runs the same check over every non-merge commit on the PR head, with the bypass variable
ignored, which is the check that does not depend on the committer's hook.

**Evidence it emits.** With `PLAN_GATE_LOG_DIR` set, a record of each action allowed or
denied and the plan that governed it, plus a git history in which each functional commit names
the plan it was made under. With a log directory set, each plan's `approve` row (who, when,
sha256 of the exact plan bytes) is in the same hash-chained log, and `plan-gate.py verify-log`
lists those rows.

**What an auditor can trace.** *A modification back to the approval that authorized it* — from
a committed change, to the plan referenced in its commit message, to the allowlist in that
plan, to the `approve` row for those exact bytes. The identity on that row is self-declared
(OS user and git config), so it shows that approval happened outside the gated agent at a
recorded time; it does not authenticate the approver. Where no log directory is set, this last
link does not exist.

**Maps to:** **SOC 2 CC8** (change management); **ISO 9001 §8.5** (controlled production /
service provision).

### D. The approved plan as a documented artifact → ISO 9001 §7.5 (documented information)

**Mechanism** ([`plan-gate`](plan-gate/); state side: [`externalized-memory`](externalized-memory/)).
Each unit of work is a versioned, inspectable plan file — YAML frontmatter stating scope,
the exact `allowed_paths`, and the exact `allowed_commands` — that the gate reads as the
authorization of record. It is not a vague intention in a chat window; it is a file that
can be version-controlled, diffed, and retained. The shared blackboard
([`externalized-memory`](externalized-memory/)) holds the surrounding cross-session state —
what was approved and what has been done — as an on-disk artifact written atomically, so it
too is documented information rather than a memory of a memory.

**Evidence it emits.** Versioned, retained documentation of intended work, its scope, and
its authorization — and a durable state record of the work's progress.

**What an auditor can trace.** *The intended scope of a unit of work and the state of record at
any handoff* (with a log directory set, who approved the plan is recorded as an `approve` row; see row C) — by reading the plan file and the blackboard, both of
which are real, diffable artifacts under version control, not testimony.

**Maps to:** **ISO 9001 §7.5** (documented information). Relevant also to **SOC 2 CC8** (the
plan as the change-management record).

### E. Externalized, atomically-written state with a staleness tripwire → durable, auditable record (supports CC7 / ISO 9001 §7.5)

**Mechanism** ([`externalized-memory`](externalized-memory/)). One on-disk state file per
project is the single source of truth across stateless agent sessions: any session reads it
first and writes it last. Writes go through an atomic write-to-temp-then-`os.replace`, so a
crash mid-write can never corrupt or half-write the record — the rename either happens or it
does not. The file records the git ref it was written against, giving every session a
session-opening **staleness tripwire** so it distrusts a cached or stale read before acting
on it. Distinct files for distinct jobs (state / mailbox / archive) keep the record readable
at a glance.

**Evidence it emits.** A durable, version-controlled record of cross-session state — what was
approved, what is in flight, what is done — that survives session death and cannot be silently
corrupted, with the git anchor making "is this current?" an observable question rather than a
hope.

**What an auditor can trace.** *The state of the work at any point, and that the record was
written durably against a known git ref* — so a reviewer can replay how state moved and confirm
the record was not a transient chat artifact. Detail offloaded to the archive remains
append-only history.

**Maps to:** **supports SOC 2 CC7** (durable, reviewable record of system state) and **ISO 9001
§7.5** (documented information, durably retained). This is a *supporting* substrate — it makes
the other controls' evidence durable and auditable; it is not itself an access or
change-management control.

### F. Hard-stop protocol + human-in-the-loop reviewer → ISO/IEC 42001 / ISO 9001 §10.2

**Mechanism** (governing posture across the suite; enforced by [`plan-gate`](plan-gate/)).
Any unauthorized tool execution or unexpected system behavior triggers an immediate halt for
manual review rather than an attempt to recover and proceed — surprise resolves toward stopping,
not improvisation. A human is the **sole authorizing authority**: the entity that proposes is not
the entity that executes, and neither is the entity that authorizes. When the system is uncertain,
unapproved, or surprised, the action does not happen — fail closed. That includes the gate's own
faults: a payload it cannot parse, or an unhandled exception inside the gate, produces a deny
(with a loud message naming the failure and the emergency bypass, which is honored and logged
even on that path), never a non-zero exit that a harness would treat as "proceed". A
worktree-anchored guard treats a plan as active for a worktree session only if an absolute
authorized path resolves under that worktree; otherwise gated writes and commands outside the
read-only set are denied (read-only inspection stays available, and a compound or
`>`-redirected command counts as read-only only if every segment is and every redirect target is
`/dev/null` or an always-writable location; PowerShell commands are checked segment by segment
too, so `Get-Content x; Remove-Item y` needs `Remove-Item y` to be allowed), and when active plans exist but none claims the
worktree the deny names that drift. A plan misaligned with where the session is actually running
therefore fails closed loudly on the first gated action.

**Evidence it emits.** Demonstrated human oversight of the AI system and a defined escalation path
for anomalous behavior — every surprise produces a halt rather than an unreviewed action. With a
log directory set, the human-authorization half is recorded as an `approve` row (row C).

**What an auditor can trace.** *That anomalies halted for review* — a denied/halted action in the
log (row B) evidences the escalation path engaging. *That a human authorized each envelope* — the
`approve` row (row C), with its self-declared identity: tamper-evident, not authentication.

**Maps to:** **ISO/IEC 42001** (human oversight of the AI system); **ISO 9001 §10.2** (nonconformity
& corrective action — the halt-for-review on unexpected behavior).

### G. Per-failure-mode register → ISO 9001 §6.1 (risk-based thinking) / SOC 2 CC9 (risk assessment)

**Mechanism** ([`plan-gate/paper.md`](plan-gate/paper.md) §5). Known failure modes are tracked in a
living register with the mitigation each forced and an **honest prevents-vs-detects status** — including
the gaps the suite only *detects* or *operationally mitigates* rather than truly fixes (e.g. write
truncation: detect-only; cross-filesystem cache lag: operational mitigation, not a fix). The register
is tied to observed incidents in a real running system, not a hypothetical threat model.

**Evidence it emits.** A live risk register linking observed incidents to their controls and to an honest
assessment of how completely each is addressed.

**What an auditor can trace.** *Which risks were identified, what mitigates each, and the residual gap* —
a documented risk-based-thinking trail with the honesty (open gaps named as gaps) that makes a risk
register credible.

**Maps to:** **ISO 9001 §6.1** (risk-based thinking); **SOC 2 CC9** (risk assessment).

### H. Structural cap on auto-loaded memory, with a per-gate bypass → controlled operation / configuration integrity (ISO/IEC 42001; supports CC6/CC7)

**Mechanism** ([`memory-cap`](memory-cap/)). A pre-action hook refuses any `Write`/`Edit`/`NotebookEdit` to the
configured memory-*index* file (shell writes are not inspected; total caps are not evaluated for
`NotebookEdit`) that would introduce an over-length index entry (default 200 chars per `- ` line)
or grow the whole file past the harness's load limit (default 200 lines and 25,000 bytes, matching
Claude Code's 200-line / 25KB auto-memory read limit) or, when the opt-in total caps are set
(`MEMORY_CAP_MAX_ENTRIES`, `MEMORY_CAP_TOTAL_CHARS`), past an entry-count or total-size limit (never wedging an index that is already over: only a
write that is over the cap *and* larger than before is refused),
denying at the boundary before the bad write lands — the same fail-closed posture as the rest of the
suite, applied to a different resource (bounded per-session context cost). Its bypass variable is
*distinct* (`MEMORY_CAP_BYPASS`), deliberately **not** shared with `plan-gate` or `commit-msg-gate`, so
a narrow, deliberate escape from one cap can never silently disable the others. The bypass is
single-use by convention (every use is logged, on stderr, so a lingering bypass is visible in the
trail). The hook is started by the harness, so the variable must be in the environment the harness
was launched with (or its settings `env` block); an `export` in the agent's own Bash tool does not
reach it; the accepted values are `on`, `1`, `true` and `yes`. An *invalid* path-matching regex falls back to the default rather than
disabling the cap; a valid-but-wrong pattern still matches the wrong file, which the code cannot detect.
An opt-in, hash-chained decision log (`MEMORY_CAP_DECISION_LOG=1` + `MEMORY_CAP_LOG_DIR`, verified with
`memory-cap.py verify-log`) records allow, deny and bypass decisions on the capped index.

**Evidence it emits.** A structurally-enforced operational bound on the index (rather than a convention nobody
enforces), plus a configuration design in which disabling one gate cannot silently disable another and an
invalid path regex falls back toward the control being on (an invalid total-cap value disables that
opt-in cap, announced on stderr).

**What an auditor can trace.** *That a stated operational limit is enforced in code rather than by convention,
and that the controls' bypasses are independent* — the per-gate bypass isolation and the invalid-regex
fallback are observable in the configuration.

**Maps to:** **ISO/IEC 42001** (controlled operation of the AI system); *supports* **SOC 2 CC6/CC7** at the
configuration-integrity level (independent bypasses; fail-closed handling of an invalid regex). This is a
resource-control and config-integrity mechanism, not a primary access or change-management control.

### I. Byte-exact generated-artifact integrity at the commit/push boundary → SOC 2 CC7/CC8 / ISO 9001 §8.5

**Mechanism** ([`generated-sink-commit-gate`](generated-sink-commit-gate/) at commit time,
[`generated-sink-prepush-gate`](generated-sink-prepush-gate/) as the push-time backstop). A
checked-in *generated* artifact — a manifest, index, schema, OpenAPI spec, or generated
README — is supposed to be a pure function of its sources, but nothing stops a hand-edit or a
stale commit from letting it drift. These gates re-run the configured generator in `--check`
mode and **refuse** (loud non-zero exit, no working-tree mutation, no auto-stage) unless the
committed artifact is a *byte-exact* regeneration. The commit gate fires only when a staged
change touches a configured source; the push gate validates the terminal artifact on *every*
push, so a stale sink that slipped past commit time (via `--no-verify` or a one-shot bypass)
is still caught before it leaves the machine. (The hook checks your tree (fast, local); CI checks
the pushed commit (authoritative). The CI half is a job adopters add to their own workflow, copied
from the push gate's `examples/ci-sink-check.yml`; it is an example, not part of this repo's own CI.
`--no-verify` on the push itself skips the hook.) Both fail closed on a missing, misconfigured, or
erroring generator — a generator that cannot run is a block, never a silent allow — and each
gate honors only its own uniquely-named, logged bypass (single-use by convention: set inline
per command; every use is logged, so a lingering bypass is visible in the trail), so escaping
one never weakens the other.

**Evidence it emits.** Proof that a derived artifact of record matches its source by
construction at the moment it enters version control, plus — when a decision-log directory is
configured — a per-decision append-only trail of each freshness check and every refusal (the
same opt-in logging as row B).

**What an auditor can trace.** *That a committed/pushed generated artifact that passed through
the hooks corresponds to the sources it claims to derive from*, and, from the log, *when a stale
artifact was caught and blocked* or a gate was bypassed by its env var. (`--no-verify` skips both
hooks without a log row; the example CI job above, once adopted, checks the pushed commit and closes that path.) The bypass isolation and fail-closed-on-misconfiguration posture are observable in
the configuration.

**Maps to:** **SOC 2 CC8** (change management — a generated artifact cannot drift from its
authorized source) and **CC7** (the decision log); **ISO 9001 §8.5** (control of production /
preservation of conformity of outputs). Like [`memory-cap`](memory-cap/) (row H), the
independent bypasses and fail-toward-on misconfiguration also *support* configuration integrity.

### J. Exclusive, enumerated access across concurrent agents → SOC 2 CC6 (least privilege / segregation)

**Mechanism** ([`scope-lease`](scope-lease/)). [`plan-gate`](plan-gate/) (row A) enumerates the paths a unit
of work *may* touch; `scope-lease` makes that hold **exclusive** across concurrent agents. A git-native,
zero-service lock claims one ref per repo-relative path (`refs/locks/<sha1(path)>`, off-branch) via a
transactional compare-and-swap — so two agents that each call `acquire` can never hold the same file at
once. With `PLAN_GATE_SCOPE_LEASE` set, plan-gate also denies a gated agent's write to a file another
agent holds a lease on (Edit/Write/NotebookEdit, Bash redirects, writer scripts, MCP path
arguments and the files named by common file commands such as `cp`, `sed -i` and `rm`, checking the spelled and the real path); with `PLAN_GATE_REQUIRE_LEASE=on`, every such
write must hold a lease. Agents are identified by `SCOPE_LEASE_OWNER`, else the session's git
branch. Not covered: whole-tree git commands and build tools admitted through `allowed_commands`,
hardlinks, nested repos or submodules, and code the agent controls; any merge-time `fence-check` is a
step you add yourself. It closes the two failures human supervision used to cover: deadlock-on-crash
(a past-deadline holder is reclaimed with a monotonic fencing token, never silently) and stale-holder-write
(a reclaimed-away holder's `fence-check` fails when you run it at your merge step). A binding boundary keeps it honest: the
lock coordinates **agents only** and never walls a human's manual merge or edits; from a non-shared ref store
it fails *loud* rather than silently degrading exclusion.

**Evidence it emits.** A record (when a log directory is configured) of which agent held which paths, for
which lock, until when (one row per successful acquire) — plus every reclaim of an expired holder, named in
that acquire row (evicted holder, deadline and the new token) and surfaced on stderr. Releases that drop at
least one scope are logged with the lock id, the lock's owner, the releasing owner and released paths; denied acquires are not logged. Exclusive
access becomes an observable, after-the-fact artifact rather than a coordination convention.

**What an auditor can trace.** *That concurrent automated actors that use the lease operated under
segregation* — no two lease-using agents holding the same file at the same time — *and* that contested
access resolved deterministically (first-mover holds; the loser is denied and writes nothing) rather than by chance or
last-writer-wins.

**Maps to:** **SOC 2 CC6** (least privilege / segregation of duties, extended to concurrent exclusivity).
Relevant also to **ISO/IEC 42001** (controlled operation of a multi-agent AI system). This is the multi-agent
extension of the row-A access control, not a separate kind of evidence.

### K. Deterministic, provably-correct resolution of generated-artifact merges → SOC 2 CC8 / ISO 9001 §8.5

**Mechanism** ([`sink-resolver`](sink-resolver/)). Row I keeps a generated artifact *byte-exact at the
commit/push boundary*; `sink-resolver` keeps it correct *at the merge boundary*. When two branches both
change the sources of a generated sink (a manifest, index, schema), a plain merge would mangle the sink or
demand a hand-resolution on a file no human should edit. `sink-resolver` instead marks the sink `merge=binary`
(git conflicts cleanly rather than line-merging it), then **regenerates the sink from the already-merged
sources, proves the result is a stable byte-exact render (the oracle), and finalizes** — the one correct
answer, since a pure render carries no intent of its own. It **escalates** (writes nothing) on any *non-sink*
conflict, and a **coverage guard** refuses to finalize a configured sink the generator did not actually
rewrite, so a peer's edit can never be silently dropped. Sound only under the loud, on-the-tin precondition
that the sink is a pure, deterministic, `--check`-able render of its sources.

**Evidence it emits.** When a decision-log directory is configured, an append-only record of each
auto-resolution (which sink, which oracle), each escalation, each fail-closed error (including a repo-root
failure), and every `check` outcome (fresh, stale, error); a no-conflict `resolve` and a dry-run that would
auto-resolve write no row — proof that a
generated artifact of record entered the merged history as a verified regeneration, not a hand-blend.

**What an auditor can trace.** *That a derived artifact remained provably consistent with its sources across
a merge* — the one place generated state silently corrupts — *and* that anything the tool could not resolve
deterministically (a real source conflict, an un-regenerated sink) was handed to a person rather than guessed.

**Maps to:** **SOC 2 CC8** (change management — a generated artifact cannot drift from its authorized source,
even through a merge); **ISO 9001 §8.5** (control of production / preservation of conformity of outputs). The
companion to row I at the merge boundary.

### L. Read-only liveness supervision of a multi-agent fleet → SOC 2 CC7 / ISO/IEC 42001 (controlled operation, monitoring)

**Mechanism** ([`liveness-scan`](liveness-scan/)). Running N autonomous agents in N worktrees creates a
supervision gap: which sessions are working, stalled, finished-but-unmerged, or *ambiguously* stalled
(crashed, or just slow?). `liveness-scan` is a **read-only reporter** that classifies each worktree on a
heartbeat-or-commit-mtime signal and surfaces the ambiguous stalls that need human judgment. It is bounded by
construction: it **never reaps**, never edits a tracked file, writes only gitignored logs, and **exits 0
always**. Its cardinal safety property is asymmetric — it may *under*-claim liveness but never *over*-claim
death — so it can feed monitoring without ever authorizing a destructive action; every recovery it emits is a
non-destructive inspect command for a person to run.

**Evidence it emits.** When a log directory is configured, a per-scan append-only digest (counts, active
plans, and each escalation with its reason) plus a human-readable escalations report — an after-the-fact
record of the fleet's operational state over time.

**What an auditor can trace.** *That a multi-agent system's operation was continuously and observably
monitored*, with anomalous (ambiguous-stall) states surfaced for human action and a logged trail of when they
occurred — without the monitor itself ever being able to take a destructive or unreviewed action.

**Maps to:** **SOC 2 CC7** (system monitoring — anomalies detected and surfaced) and **ISO/IEC 42001**
(controlled, observable operation of an AI system; human oversight of automated actors). A monitoring control,
deliberately separated from any enforcement so the observer can never become an unreviewed actor.

### M. Detection of test-evidence tampering in the change process → SOC 2 CC4 / CC8 / ISO 9001 §8.6

**Mechanism** ([`test-protection-guard`](test-protection-guard/)). A test suite is only *evidence* if its
assertions change when the spec changes — not when a correctly-failing assertion is quietly edited to match
buggy output so a change can ship "green." `test-protection-guard` is an **advisory, detective** control
(deliberately *not* fail-closed, unlike the other gates): on a commit that changes/removes an existing test
assertion **and** edits non-test source in the same change, with no `TEST-CORRECTNESS:` justification, it
records and surfaces the coupling. It never blocks — its teeth are the human review of its append-only log at
close-out, the way a monitoring control's value is in the review, not in an alarm. It is the detective
complement to the preventive [`eslint-plugin-strictlock`](eslint-plugin-strictlock/): born-weak tests and
silently-rewritten tests are the two ways a test stops being evidence.

**Evidence it emits.** A decision log (JSONL) of every coupled change — the test and source files, the
changed-out assertion lines, whether a justification was given, and flagged-vs-justified — a trail of whether
a verification control (the test) was modified in lockstep with the code it is supposed to check.

**What an auditor can trace.** *That changes to test assertions accompanying code changes were surfaced and
reviewable*, with unjustified couplings flagged for human judgment — i.e. the suite's verification evidence
was monitored against silent weakening, even when the change was authored by an autonomous agent.

**Maps to:** **SOC 2 CC4.1** (monitoring of controls — the effectiveness of the test suite as a control is
itself observed) and **CC8** (change management — a change cannot silently redefine the test that authorizes
it); **ISO 9001 §8.6** (release of outputs — verification evidence is preserved, not retrofitted). A
detective control, by design advisory so a false positive never wedges legitimate work.

---

## Two things to notice

**First, the evidence comes from the gates themselves.** There is no separate "audit logging
feature" or "least-privilege module": the gates write the records as they decide, wherever you
have switched logging on (it is opt-in). The failure-handling machinery and the compliance
machinery are the same machinery.

**Second, the same handful of mechanisms satisfies criteria across three different frameworks at
once** — a security framework (SOC 2), a quality framework (ISO 9001), and an AI-management framework
(ISO/IEC 42001) — because all three are, at bottom, asking the same question:

> *Can you show that this system only did what it was authorized to do, and prove it after the fact?*

A fail-closed gate that is running, with its logging switched on, answers **yes for the actions it
sees**, within the limits listed in each row (for example, approval identity is self-declared).
This document is a mapping, not a full closure log;
its only job is to show **where the evidence already lives** so that, when a real compliance program
needs it, it is already being produced.

---

## License

Apache-2.0. Copyright 2026 TDM Technologies LLC. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
