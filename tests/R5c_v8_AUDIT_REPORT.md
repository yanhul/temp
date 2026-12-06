# R5c v8 — Audit report (remediation of the independent v7 review)

**Security verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.** PASS below = DOCUMENT PASS only.

## Files
Read: review attachment (whole); v7 by section map + exact-string anchors (edit script aborts unless each anchor matches exactly once); `sha256sum -c SHA256SUMS.v7` OK before editing. Created: `R5c_L6_VERIFIER_ISOLATION_SPEC_v8.md`, this report, `R5c_v8_HASH_REPORT.md`, `SHA256SUMS.v8`. Modified: none (v1–v7 unchanged; see hash report).

## Disposition
| Review item | v8 disposition | Remaining |
|---|---|---|
| Q19 startup-recovery ordering (deadlock between SR-5.2(4) and LR-4) | FIXED IN DOCUMENT (SV-1…SV-9; SR-5.2(4a)) | platform evidence (Q16); NOT RUN |
| Non-recursive HWM digest | FIXED IN DOCUMENT (SR-5.2(1)) | — |
| S6a no-replace primitive; directory creation/durability | FIXED IN DOCUMENT (S6a, LR-14, H1) | Q16: primitive availability per platform |
| Q18-A manifest-version binding | FIXED IN DOCUMENT (EFE-7, atomic step 2) | — |
| Q18-B resource trust (R-EFE-RES) | BLOCKED | independent mechanism or signed risk acceptance |
| Q18-C EFE-8 post-commit | BLOCKED (stated explicitly; `efe_enabled` stays false even under scoped lift) | protocol |
| Q18 / Q19 / Q20 overall | BLOCKED | implementation evidence, Q16/Q8b, independent review |

## Traceability
| Change | v7 location | Invariant | Transitions / crash points | Tests (positive / negative) | Mutations |
|---|---|---|---|---|---|
| J-01 | SR-5.2(4), (11) LR-4 | committed transaction interrupted before S6b always recoverable; pending accepted only on exact match | H7/H8; CP15-5, CP15-6, CP15-6a, CP15-6b, CP24 | RT-S8, RT-S0b / RT-S5 | M-S8 (over-strict ordering) |
| J-02 | SR-5.2(1)(2) | `d` over payload only | H2, H4 | RT-S9 | M-S9 |
| J-03 | S6a, LR table | atomic no-replace; layout only from provisioning | H1, H2; CP15-6a | RT-S10, RT-S11 | M-S10, M-S11 |
| J-04 | EFE-7, atomic steps | one pinned manifest version for signature + revocation | E7b; CP22 | RT-A9-P / RT-A14 | M-A14 |
| J-05 | EFE-5/6/8, §9 item 13 | EFE disabled while EFE-8 / R-EFE-RES open | E7b | RT-A13 | M-A13 |

## Self-audit
`v8check.py` (structural + cross-reference; not semantic evidence):
```
[1] structural: 49 SR blocks checked
[2] mutation rows: 73
[2] BLOCKERs: ['Q1', 'Q5', 'Q6', 'Q7', 'Q8b', 'Q9', 'Q11', 'Q12', 'Q14', 'Q15', 'Q16', 'Q17', 'Q18', 'Q19', 'Q20'] (15)
[3] crash rows: 38; §6.7 rows: 56
FAILS: none
```
Manual (v8 §13.5): V8-1…V8-5 DOCUMENT PASS. Reviewer: authoring agent only; independent review required.

## Tests / mutations
NOT RUN. KILLED: none.

## Remaining blockers
Q1, Q5, Q6, Q7, Q8b, Q9, Q11, Q12, Q14, Q15, Q16, Q17, Q18, Q19, Q20.

## Scope
No source/test/runtime change; no test or mutation run; no commit, push, PR, merge, deploy; no provider/key/config change.
