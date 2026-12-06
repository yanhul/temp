# R5c v6 — Audit report (F-01 / F-03 / F-06)

This file combines four deliverables: `R5c_v6_AUDIT_REPORT` (§A–§C, §E, §G, §H), the traceability chains (§C.2), `R5c_v6_BLOCKER_REGISTER` (§D) and `R5c_v6_EVIDENCE_REGISTER` (§F). `R5c_v6_CHANGELOG` is §0.-1 of the v6 specification. `R5c_v6_HASH_REPORT` is a separate file, so that it can hash this one.

**Security verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.** Every PASS in this report is at **document** level.

Output directory: `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/`

---

## A. Files

**Read**
| File | Extent |
|---|---|
| `/mnt/user-data/uploads/62b1a001-attachment.txt` (task) | whole |
| `/mnt/user-data/uploads/b3cd22ea-attachment.txt` (acceptance criteria) | whole |
| `R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md` | lines 1–31 (header), 327–397 (SR-2.6, SR-2.7, **SR-2.8**), 539–591 (SR-5.2), 660–883 (SR-5.7–SR-7.4), 960–1074 (Area 10, SR-M.1–M.3), 1096–1366 (§5–§9), 1374–1400 (§11), 1509–1532 (§14). Section map of the whole file by `grep`. The remaining sections (SR-1.x, SR-3.x, SR-4.1–4.6, SR-5.3–5.6, Areas 8–9, §4, §11.1, §12–§13) were written in this session in v4/v5 and were not re-read line by line for v6; v6 edits there are limited to exact-string replacements that the edit script verified to match exactly once |
| `SHA256SUMS` | verified with `sha256sum -c` (v1–v5 OK) |

**Created**
| File | Purpose |
|---|---|
| `R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md` | full, standalone v6 specification (includes the changelog §0.-1, blocker register §11, residual register §14, self-audit §13.3) |
| `R5c_v6_AUDIT_REPORT.md` | this file |
| `R5c_v6_HASH_REPORT.md` | hash evidence |
| `SHA256SUMS.v6` | checksums for v1–v6 and the v6 reports (`SHA256SUMS` left untouched) |

**Modified:** none. v1–v5, `SHA256SUMS` and `R5c_v5_DELIVERY_REPORT.md` are unchanged (see the hash report).
Working scripts (outside the repository): `/home/claude/v6edits.py`, `/home/claude/v6check.py`.

---

## B. Findings

| Finding | Disposition | Sections | Cause in v5 | Change | Closure condition |
|---|---|---|---|---|---|
| F-01 EFE / anomaly retry | **FIXED IN DOCUMENT** (consistency); function **STILL BLOCKED** (Q18) | SR-6.2, SR-6.3, SR-6.4, SR-7.2, SR-4.7(a2), Area 10, §5, §5.1 CP20, §6.0–§6.2, §6.7, §9 items 11 & 13, §11 Q18 | §6.2 allowed replacement only after `NOT_CONSUMED_FINAL` while SR-7.2(c) allowed it after anomaly + EFE; SR-7.2(b) ambiguous; no EFE contract; effect machine had no anomaly edge from `RETRY_PREPARED`; no full/scoped-lift rule | two independent replacement bases; exact (b) list; EFE-1…8 contract, all NOT SPECIFIED; "never EFE" list; anomaly never → `NOT_CONSUMED_FINAL`; E10/E11; full vs scoped lift | Q18 closed with EFE-1…8 + IPC (DOC-G2) specified and evidenced; RT-A0…A8 executed; M-A1…A7 KILLED with logs |
| F-03 recovery mode | **FIXED IN DOCUMENT**; R1/R2 **STILL BLOCKED** (Q1) | SR-6.2 table, SR-6.4 items 1–8, §5 ops, §5.1 CP6/CP19/CP21, §6.2 P5/P9–P13, §6.7 | `release_permit` combined first release and R1; episode opening not atomic; R1/R2 could be set without evidence | `release_permit` / `retransmit_permit` split with the required precondition table; atomic episode opening; `RECOVERY_MODE_DISABLED`; restart never resets mode | Q1 + per-G-SU evidence on a real G; RT-R0…R8 executed; M-R1…R8 KILLED |
| F-06 HWM / crash | **FIXED IN DOCUMENT** for ordering, adoption, reason codes, release-after-S6; **STILL BLOCKED** for S0 (Q19) and serialization (Q20) | SR-5.2 (order, result-code table, named tests), §5.1 CP15-x, §6.4, §6.7 H1–H6, SR-M.3 | RT-C-ORD had S4 in Tier-L; no M-C13/M-C14; mixed reason codes; RT-C15-7 mislabelled as the S5–S6 window; S0 and serialization unspecified | tier orders; M-C13/RT-C4e, M-C14/RT-C4f; caller vs diagnostic codes; RT-REL + RT-C15-6/7 `release_count` assertions; Q19 and Q20 with missing content listed | Q12, Q16, Q19, Q20 closed; RT-C* executed on real platforms; M-C* KILLED |
| (v5 numbering) RT-C15-7 | **FIXED IN DOCUMENT** | SR-5.2, SR-M.3 | the task text asks to fix "RT-C15-7" for the S5–S6 window; in v5 CP15-7 is S6–S7, and the S5–S6 window is CP15-6. v6 keeps RT-C15-k ↔ CP15-k, assigns S5–S6 to RT-C15-6, adds RT-REL (in-run assertion at the S5 and S6 hooks, kills M-C11 before any restart), and makes RT-C15-7 assert `release_count = 0` at S6 as well | as F-06 |

---

## C. Change matrix and traceability

### C.1 Change matrix

| Section | Finding | Old content (v5) | Change (v6) | Cross-reference | Status |
|---|---|---|---|---|---|
| SR-7.2(b) | F-01 | "a final signed status for every outstanding permit or lease" | exact list of qualifying statuses; anomaly only with (c) | §6.7 E7 | DOCUMENT_REVIEWED |
| SR-7.2(c) + EFE contract | F-01 | EFE described in one sentence; "or recovery protocol" | EFE-1…8 table, all NOT SPECIFIED; "never EFE" list; no IPC (DOC-G2) | Q18, §9 11/13 | DOCUMENT_REVIEWED; Q18 BLOCKED |
| SR-6.2 | F-01, F-03 | one invariant paragraph | precondition table for first release vs retransmission; replacement bases (i)/(ii) | §5, §6.2 | DOCUMENT_REVIEWED |
| SR-6.3 | F-01 | "the effect stays `UNKNOWN`" during `SENT`/`RECONCILING` | "effect not advanced (stays `RETRY_PREPARED`)", anomaly → `UNKNOWN` via E10; same restriction | §6.1 | DOCUMENT_REVIEWED |
| SR-6.4 recovery mode | F-03 | items 1–7 | items 1–8: atomic episode opening, R1/R2 disabled without evidence, mode-bound operations, restart rule | §5, CP19, CP21 | DOCUMENT_REVIEWED |
| SR-6.4 tests | F-03 | RT-R0…R4 | + RT-R5, RT-R6, RT-R7-P, RT-R7, RT-R8; RT-R0 clarified (test double ≠ evidence) | SR-M.3 | TEST_SPECIFIED |
| SR-7.2 tests | F-01 | RT-A0…A4 | + RT-A5, RT-A6-P, RT-A6, RT-A7, RT-A8 | SR-M.3 | TEST_SPECIFIED |
| SR-5.2(2) | F-06 | single order S0…S7 | per-tier order; Q19 (S0) and Q20 (serialization) BLOCKED notes with properties P1–P5 | §6.4, §11 | DOCUMENT_REVIEWED |
| SR-5.2 result codes | F-06 | `HWM_GENERATION_INVALID` used as both | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; 13 internal diagnostics | SR-M.3 | DOCUMENT_REVIEWED |
| SR-5.2 named tests | F-06 | RT-C4-P, a…d, RT-C15-*, RT-C-ORD | RT-C0, RT-C4a1/a2, c-1/c-2, e, f, RT-REL, RT-C-ORD-A/L, RT-C16-0…3, release-count assertions | SR-M.3 | TEST_SPECIFIED |
| SR-M.3 | all | 4 columns, 42 rows, positive controls on few rows | 5 columns, 52 rows, positive control on every row (M-P2: BLOCKED, DOC-G3) | §1.1 | TEST_SPECIFIED; none run |
| §5 IPC | F-01, F-03 | `release_permit` with two branches | `release_permit` (first only) + `retransmit_permit`; `set_recovery_mode` disabled-mode refusal; `submit_gateway_status` conflict rule | SR-6.2, SR-6.4 | DOCUMENT_REVIEWED |
| §5.1 | F-01, F-03, F-06 | CP1–CP20 | CP15-4 Tier-A only; release-count notes at CP15-6/7; CP20 one-commit; CP21 new; EFE and serialization rows marked undefined | §5.3 | DOCUMENT_REVIEWED |
| §5.3 | all | — | external-action register X1–X11 | SR-2.8 | DOCUMENT_REVIEWED; X10 DOC-G4 |
| §6.1 / §6.2 / §6.4 | all | unnumbered edges | numbered edges E1–E12, P1–P16; tier-specific HWM lines | §6.7 | DOCUMENT_REVIEWED |
| §6.7 | all | — | precondition / commit point / postcondition / failure tables for E, P, K, H, L, G (54 rows) | §5.3 | DOCUMENT_REVIEWED |
| §9 | F-01, F-03, F-06 | items 11–12 | items 11–13: full vs scoped lift; Q19/Q20 in item 10 | §11 | DOCUMENT_REVIEWED |
| §11 / §11.1 | F-01, F-06 | Q18 | Q18 contract; Q19, Q20 new | §9, §14 | BLOCKED |
| §13.3 / §14 | all | — | v6 self-audit; residual risk register table | — | DOCUMENT_REVIEWED |

### C.2 Traceability chains

`TRACEABILITY_GAP` = the sources define no such link; it was not filled by assumption. "Evidence" is `NOT_EXECUTED` for every chain: no test or mutation has run.

| Finding | Source (v5) | Required invariant | Changed section (v6) | IPC | State transition | Crash point | Mutation | Regression test (+positive control) | Evidence | Closure condition |
|---|---|---|---|---|---|---|---|---|---|---|
| F-01a anomaly terminal | SR-6.1, §6.2 | anomaly permit never mapped/retransmitted/→NCF | SR-6.2, §6.2 P16 | `map_attempt`, `retransmit_permit`, `request_tombstone`, `submit_gateway_status` | P7, P16 | CP20 | M-A4, M-A6, M-A7 | RT-A4, RT-A6, RT-A7 (+RT-G0, RT-A6-P, RT-G12-P) | NOT_EXECUTED | tests run, mutants KILLED |
| F-01b retry refused without EFE | SR-7.2(c) | retry needs (a)(b)(c); (c) unmeetable while Q18 open | SR-7.2, §5 `request_retry` | `request_retry` | E7, E8 | CP2 (stored response) | M-A1, M-A2, M-A5 | RT-A1, RT-A2, RT-A5 (+RT-A0) | NOT_EXECUTED | as above |
| F-01c no replacement for anomaly attempt | SR-6.3, §6.2 | replacement only on basis (i) or (ii) | SR-6.2, SR-6.4, §6.2 P1 | `request_retry` → permit flow | P1, E10 | CP20 | M-A3 | RT-A3 (+RT-A8) | NOT_EXECUTED | as above |
| F-01d EFE contract | SR-7.2(c) | EFE-1…8 | SR-7.2 | **TRACEABILITY_GAP DOC-G2** (no EFE operation) | E7 with (c) (DISABLED) | **TRACEABILITY_GAP** (no EFE crash point) | none possible until Q18 | none possible until Q18 | NOT_EXECUTED | Q18 |
| F-01e scoped lift | §9 | lift may not enable anomaly retry indirectly | §9 items 11, 13 | — | — | — | — | — | NOT_EXECUTED | signed scope statement |
| F-03a first release independent | SR-6.2, §5 | no mode condition on `ISSUED` release | SR-6.2 table, §5 | `release_permit` | P5 | CP5, CP6 | M-R5 | RT-R5 (over-strict; counterpart RT-R6) | NOT_EXECUTED | tests run, M-R5 KILLED |
| F-03b retransmit only in R1 | SR-6.4 | R1 + enabled; else zero calls | SR-6.2 table, SR-6.4(5) | `retransmit_permit` | P12, P13 | CP6, CP19 | M-R6, M-G12 | RT-R6, RT-G12 (+RT-G12-P) | NOT_EXECUTED | + Q1 for enabling |
| F-03c mode durable & immutable | SR-6.4 | CAS before action; immutable; restart | SR-6.4(2)(4)(7) | `set_recovery_mode` | P10, P13 | CP19, CP6, CP10, CP21 | M-R1, M-R2, M-R3 | RT-R1, RT-R2, RT-R3 (+RT-R0) | NOT_EXECUTED | as above |
| F-03d concurrency | SR-6.4 | one CAS wins; loser no call | SR-6.4(6), §5.1 | `set_recovery_mode`, `retransmit_permit` | P10 | — (concurrency, not crash) | M-R4 | RT-R4 (+RT-R0) | NOT_EXECUTED | as above |
| F-03e atomic episode opening | SR-6.4 | state + episode_id + NONE in one commit | SR-6.4(1), §6.2 P9 | `submit_gateway_status`, `reconcile_permit` | P9 | CP21 | M-R7 | RT-R7 (+RT-R7-P) | NOT_EXECUTED | as above |
| F-03f R1/R2 disabled | SR-6.4 | no R1/R2 without G-SU evidence | SR-6.4(3) | `set_recovery_mode` | P10, P13 | — | M-R8 | RT-R8 (+RT-R0) | NOT_EXECUTED | Q1 |
| F-06a tier ordering | SR-5.2(2) | Tier-L has no S4 | SR-5.2, §6.4 | — (internal) | H2 | CP15-0…8 | M-C12 | RT-C-ORD-A, RT-C-ORD-L (+RT-C0) | NOT_EXECUTED | tests run on Q8b platforms |
| F-06b temp adoption | SR-5.2(6) | exact digest/epoch/seq/prev/ledger match | SR-5.2 tests | — | H4, H5 | CP15-5 | M-C4, M-C8, M-C9, M-C13, M-C14, M-C10 | RT-C4a1…RT-C4f (+RT-C4-P) | NOT_EXECUTED | + Q12; RT-C4f also Q19 |
| F-06c reason codes | SR-5.2 | caller code ≠ diagnostic | SR-5.2 table, SR-M.3 | every expiry-sensitive op | H5 | — | M-C4, M-C8, M-C9, M-C13, M-C14 | as F-06b | NOT_EXECUTED | as above |
| F-06d release after S6 | SR-5.2(2), SR-2.8 | `release_count = 0` before S6 completes | SR-5.2 tests, CP15-6/7 | X9 | H2 | CP15-6, CP15-7 | M-C11 | RT-REL, RT-C15-6 (+RT-C15-8) | NOT_EXECUTED | tests run |
| F-06e S0 pending segment | SR-5.2(2)(5), SR-2.8 | **not defined** | SR-5.2 Q19 note | — | H2 | CP15-0 (partial) | **TRACEABILITY_GAP** (no mutant can be defined for undefined semantics) | RT-C15-0…3 cover only the existing discard rule | NOT_EXECUTED | Q19 |
| F-06f serialization | SR-2.3, SR-2.8, SR-5.2 | properties P1–P5 | SR-5.2 Q20 note | — | H2 | **TRACEABILITY_GAP** (no crash rows for concurrent commits) | M-C15 | RT-C16-1…3 (+RT-C16-0) | NOT_EXECUTED | Q20 |

---

## D. Blocker register (`R5c_v6_BLOCKER_REGISTER`)

All BLOCKERs from v5 are kept; Q19 and Q20 are new. No blocker was closed.

| Blocker | Missing evidence / decision | Domain / owner to provide | Closure condition |
|---|---|---|---|
| Q1 | whether G implements signed statuses, G-SU-1…6 (incl. 1a…1e), manifest channel, TTL checks, fences | Gateway owner | per-item SR-4.6 test logs against a named G build |
| Q5 | `rollback_tol`, `drift_tol`, `forward_jump_max_offline`; outage procedure | platform / policy owner | signed manifest values + T-5.7 logs |
| Q6 | `max_ttl[purpose]`, `max_skew` | policy owner | signed manifest policy + T-5.4 logs |
| Q7 | issuer of contract (N9) and evidence (N10) attestations | architecture owner | §2.2 row + SR-3.4 table |
| Q8b | target platforms | platform owner | signed platform list |
| Q9 | admin domain, K_A custody, threshold, reset workflow | admin domain | custody statement + SR-4.5 drill log |
| Q11 | custody domain of each provider (IND-0/IND-1) | deployment owner | `custody_domain` entries + §4 evidence |
| Q12 | Tier-A mechanism or signed Tier-L acceptance | platform owner + risk owner | Tier-A tests on a real anchor, or signed acceptance |
| Q14 | provider lease verification, single use, signed lease status | each provider | per-provider SR-2.7 logs |
| Q15 | independent verification for promotion | architecture owner | spec revision for SR-7.4(ii) + tests |
| Q16 | create/rename/fsync durability on target filesystems | platform owner | crash/power-loss logs per platform |
| Q17 | monotonic clock across suspend / migration | platform owner | suspend/migration logs |
| Q18 | EFE-1…8 (issuer, trust anchor, independence from W and G, binding, anti-replay, non-execution scope, future non-execution, revocation/expiry, conflict) + EFE IPC and crash point | owner of the protected resource + architecture owner | spec revision + EFE key in manifest + §4 evidence + tests |
| Q19 | pending-segment naming, mode/owner, encoding/digest, prev-head binding, directory fsync, missing/corrupt/truncated/duplicate handling, startup recovery | V design owner | spec revision + RT-C4f, RT-C15-0…3 |
| Q20 | HWM commit serialization mechanism and second-process exclusion | V design owner (+ platform for Q8b/Q16 dependencies) | spec revision meeting P1–P5 + RT-C16-0…3 + M-C15 |

Document-level gaps recorded (not BLOCKERs on their own; each must be resolved by a spec revision): DOC-G1 replacement after unreleased `EXPIRED`/`REVOKED` (liveness only); DOC-G2 EFE IPC and crash point (part of Q18); DOC-G3 M-P2 positive control (needs Q15); DOC-G4 alert durability/ordering (X10).

---

## E. Test / mutation disposition

| Category | Count | Detail |
|---|---|---|
| Test specifications written (all levels, cumulative in v6) | RT-A0…A8 (incl. A6-P), RT-R0…R8 (incl. R7-P), RT-C0, RT-C4-P/a1/a2/b/c-1/c-2/d/e/f, RT-C15-0…8, RT-REL, RT-C-ORD-A/L, RT-C16-0…3, RT-G0, RT-G6-P, RT-G9-P, RT-G12/12-P, RT-G13a/a-P/b/c, plus inherited | `TEST_SPECIFIED` |
| Tests actually executed | **0** | — |
| Mutations actually executed | **0** | — |
| Mutations KILLED with a log | **0** | 52 rows in SR-M.3, all `TEST_SPECIFIED` |
| Positive controls with evidence | **0** | every row names one (M-P2: BLOCKED) |
| X06 / X10 | unchanged | X06 OPEN; X10 OPEN on R5b, OBSOLETE for v2+; never KILLED |

---

## F. Evidence register (`R5c_v6_EVIDENCE_REGISTER`)

Status levels: `DOCUMENT_REVIEWED` < `TEST_SPECIFIED` < `TEST_EXECUTED` < `MUTATION_KILLED` < `INDEPENDENTLY_VERIFIED`. Nothing in this register is above `DOCUMENT_REVIEWED` except the hash entries, which are integrity evidence only.

| ID | Claim | Source / artifact | Actor | Environment / time | Method | Actual result | Integrity / authenticity | Limitation | Level |
|---|---|---|---|---|---|---|---|---|---|
| EV-01 | v1–v5 bytes match `SHA256SUMS` at the start of this task | `SHA256SUMS` | this agent session (Claude) | Anthropic cloud container, root, 2026-12-05 ~22:00 +07 | `sha256sum -c SHA256SUMS` | 5 × OK | unsigned; same session wrote v4/v5 and `SHA256SUMS` | integrity only; no authenticity | hash |
| EV-02 | v5 unchanged by this task | v5 file | same | same | `sha256sum` before and after (hash report) | identical | as EV-01 | as EV-01 | hash |
| EV-03 | v6 passes the document checks | `v6check.py` output (§G) | same | same | script over v6 | `FAILS: none` | script not independently reviewed | structural and cross-reference only; not semantic correctness | DOCUMENT_REVIEWED |
| EV-04 | F-01/F-03/F-06 contradictions removed in text | v6 §0.-1, §13.3 | same (authoring agent) | same | manual review against v5 | see §B | none | self-review by the author; not independent | DOCUMENT_REVIEWED |
| EV-05 | all RT/M items in v6 | v6 SR-M.3 etc. | same | — | written | specified | — | not executed | TEST_SPECIFIED |
| EV-06 | inherited R5b evidence (`20261205-r5b-round2-review/`) | other folder | earlier sessions | — | not re-examined in this task | — | see v6 §12 | chat-only items remain unsaved | unchanged |

Evidence missing (required by the gate, none produced): every SR test, every §4 row, every crash drill, every mutation run, every G-SU item, Tier-A anchor tests, platform evidence for Q8b/Q16/Q17, independent review.

---

## G. Document-check output (`python3 -I /home/claude/v6check.py R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md`)

```
[1] structural: 49 SR blocks checked
[2] mutation rows: 52
[2] BLOCKERs: ['Q1', 'Q5', 'Q6', 'Q7', 'Q8b', 'Q9', 'Q11', 'Q12', 'Q14', 'Q15', 'Q16', 'Q17', 'Q18', 'Q19', 'Q20'] (15)
[3] crash rows: 29; §6.7 rows: 54
FAILS: none
exit=0
```
What the checks cover: SR template completeness; mutation rows (5 columns, killing test, expected result, positive control, tests defined outside the table, required new rows present, no duplicates); §1.1 ids; BLOCKERs present in §9/§11.1/§14; permit edges (no `RECONCILING → SENT`, no exit from `CONSUMED_ANOMALY`, no released → `EXPIRED`/`REVOKED`, no anomaly → `NOT_CONSUMED_FINAL`); no `SENT(n)` in normative sections; a §6.7 row for every E/P/K/H/L/G id; crash rows CP1–CP21 incl. CP15-0…8; Tier-L order in three places; stale v5 phrases outside quoted history. They do **not** prove semantic correctness. First run found 9 defects (4 positive controls defined only in the table, 5 stale v5 references in §1.1); all fixed and re-run.

---

## H. Scope confirmation and acceptance decision

- No source code was modified. No implementation test was run. No runtime was changed.
- No commit, push, PR, merge or deploy. No provider, secret, key, permission or external service was touched. No Gateway or provider operation.
- v1–v5 were not modified (hash report). No blocker was resolved by assumption; no EFE issuer, key, custody domain or protocol was assumed.
- Executed: `sha256sum`, `stat`, `diff`, `wc`, `date`, and the Python edit/check scripts on documentation files only.

**Final acceptance decision: DELIVERABLE COMPLETE.**
Basis: every deliverable exists and was re-read by the check script; the self-audit (v6 §13.3, §G) found no open unrecorded document defect; known gaps are recorded as BLOCKERs (Q19, Q20, Q18) or `TRACEABILITY_GAP`s (DOC-G1…G4); hash status is reported from real command output. Limitation: the self-audit is by the authoring agent, not independent. An independent review of v6 is still required.

`DELIVERABLE COMPLETE` ≠ SECURITY PASS, IMPLEMENTATION PASS, PROMOTION AUTHORIZED or DEPLOYMENT AUTHORIZED.

**Security verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.**
