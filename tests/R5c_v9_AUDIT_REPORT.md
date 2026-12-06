# R5c v9 — Audit report (CP15-6a/6b durability only)

**Security verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.** PASS = DOCUMENT PASS only.

Read: review text (chat message); v8 via section anchors (exact-match edits); `sha256sum -c SHA256SUMS.v8` all OK before editing. Created: `R5c_L6_VERIFIER_ISOLATION_SPEC_v9.md`, this report, `R5c_v9_HASH_REPORT.md`, `SHA256SUMS.v9`. Modified: none (v1–v8 unchanged; see hash report).

| Finding | Disposition | Change | Tests / mutation | Remaining |
|---|---|---|---|---|
| CP15-6a/6b: segment in `committed/` served without re-establishing directory durability (v8 SR-5.2(4a) SV-6) | FIXED IN DOCUMENT | SV-6b: fsync `committed/` then `pending/` in both SV-6 branches, every startup, before SV-7; failure → `CLOCK_STATE_UNAVAILABLE`, no serving. CP15-6a/6b, §6.7 H7 updated. IPC: no impact (startup-internal) | RT-S12 (crash-consistency harness, second power loss, fsync-failure variant); M-S12 killed by RT-S12; positive control RT-S8 | Q16 platform evidence; NOT RUN |
| Q18-B, Q18-C | BLOCKED (unchanged) | — | — | as v8 |
| Q19 / Q20 overall | BLOCKED | — | — | implementation evidence, Q16/Q8b, independent review |

`v9check.py` (structural/cross-reference; not semantic evidence):
```
[1] structural: 49 SR blocks checked
[2] mutation rows: 74
[2] BLOCKERs: ['Q1', 'Q5', 'Q6', 'Q7', 'Q8b', 'Q9', 'Q11', 'Q12', 'Q14', 'Q15', 'Q16', 'Q17', 'Q18', 'Q19', 'Q20'] (15)
[3] crash rows: 38; §6.7 rows: 56
FAILS: none
```
Tests/mutations: NOT RUN; KILLED: none. Blockers: Q1, Q5, Q6, Q7, Q8b, Q9, Q11, Q12, Q14, Q15, Q16, Q17, Q18, Q19, Q20.
Scope: no source/test/runtime change; no test or mutation run; no commit, push, PR, merge, deploy.

**Upload note:** for independent SHA-256 recomputation, upload all four v9 files together, including `R5c_v9_HASH_REPORT.md` and `SHA256SUMS.v9`. (The reviewer found the v8 hash report and SHA256SUMS.v8 missing from `yanhul/temp/tests`.)
