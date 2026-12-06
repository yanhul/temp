# R5c v7 — Audit report (Q18 / Q19 / Q20)

**Security verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.** Every PASS below is **DOCUMENT PASS**; there is no IMPLEMENTATION PASS. Output directory: `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/`.

## 1. Files
**Read:** the task attachment (whole); v6 spec: section map by `grep`, lines 568–599 (SR-5.2 items 1–9) and 911–937 (SR-7.2 + EFE table) read in full; every other v6 edit target was matched by exact unique string (the edit script aborts on 0 or >1 match). `R5c_v6_AUDIT_REPORT.md`, `R5c_v6_HASH_REPORT.md`: produced in the previous turn, not re-read; checked by hash only. `SHA256SUMS.v6`: `sha256sum -c` (all OK). The repo URL in the task (`yanhul/temp/tests`) was not used: the v6 files are in `yanhul/aios-security-evidence` (local clone); no scope expansion.
**Created:** `R5c_L6_VERIFIER_ISOLATION_SPEC_v7.md`, `R5c_v7_AUDIT_REPORT.md`, `R5c_v7_HASH_REPORT.md`, `SHA256SUMS.v7`.
**Modified:** none. v1–v6 and their companions unchanged (hash report: v6 before = after; `sha256sum -c SHA256SUMS.v6` OK).

## 2. Finding → disposition

| Finding (v6 location) | Disposition | Reason / remaining |
|---|---|---|
| Q18 issuer trust boundary (SR-7.2 EFE-1, EFE-2) | **PARTIALLY FIXED** | requirements, exclusion set, trust anchor and signature verification specified; issuer identity/key/custody is an owner decision; §4 independence evidence absent |
| Q18 atomic single use (SR-7.2 EFE-4; DOC-G2) | **FIXED IN DOCUMENT** | one serialized commit, no reservation state, CP22, M-A9…A13; function stays DISABLED (`efe_enabled = false`) |
| Q18 EFE-5/6 relation to protected resource | **PARTIALLY FIXED** | journal checkpoint + resource refusal record specified; resource support unevidenced; residual R-EFE-RES |
| Q18 EFE-8 conflict after commit | **BLOCKED** | handling beyond alert + promotion block not specified |
| Q20 serialization S0–S6 (SR-5.2(2) note) | **FIXED IN DOCUMENT** | L…S6b critical section, base read inside, in-process + per-store lock, ownership, fail-stop, guards; platform lock semantics unevidenced (Q8b/Q16) |
| Q19 S0 definition + directory durability (SR-5.2(2) note) | **FIXED IN DOCUMENT** | S0a–S0d, naming, mode/owner, canonical encoding, digest, head chain, S6a–S6b; platform semantics unevidenced (Q16) |
| Q19 crash recovery (SR-5.2(5)) | **FIXED IN DOCUMENT** | LR-1…LR-13; referenced-and-broken fails closed; unreferenced quarantined |
| Overall Q18 / Q19 / Q20 BLOCKER status | **BLOCKED** | design ≠ closure: no implementation, no test, no independent review |

## 3. Traceability (per change)

| Change | v6 location | New invariant | Transitions | Crash points / interleavings | Positive / negative control | Mutations (kill condition) | Updated sections |
|---|---|---|---|---|---|---|---|
| EFE trust boundary | SR-7.2 EFE-1/2/3 | issuer domain ∉ {W, G, S, V, exec/attest-capable providers, resource authority}; evidence per excluded domain | E7b | — | RT-A9-P / RT-A11 | M-A11 (independence-failing issuer accepted) | SR-7.2, §11 Q18 |
| EFE atomic single use | SR-7.2 EFE-4, §5 (none), DOC-G2 | verify (pure) → one commit {EFE use, replacement, `RETRY_PREPARED`} | E7b, P1 | CP22 at L…S7; N concurrent same EFE; two EFEs same permit | RT-A9-P / RT-A9, RT-A10, RT-A12, RT-A13 | M-A9 (2nd `RETRY_PREPARED`), M-A10 (partial subset after crash), M-A12 (2nd replacement), M-A13 (enabled when disabled) | SR-7.2, §5, §5.1, §5.3 X11, §6.7, SR-M.3, Area 10 |
| Serializer L…S6b | SR-5.2(2) "Commit serialization — BLOCKED" | P1–P5 (v7 wording); base read inside L | H2 | CP15-L, CP23; interleavings at L, S0a…S6b; stale base; queued tx at crash; I/O failure | RT-C16-0 / RT-C16-1…8 | M-C15 (no serializer), M-C16 (S0 outside), M-C17 (release before S6b), M-C18 (no store lock), M-C19 (continue after failure) | SR-5.2(2)(12), §5.1, §6.4, §6.7, SR-M.3, Area 10 |
| S0a–S0d, S6a–S6b | SR-5.2(2) "S0 is under-specified" | directory entry durable before any reference; release after S6b | H2 | CP15-0a…0d, CP15-6a/6b | RT-S0, RT-S0b / RT-S1 | M-S1 (segment missing after power loss) | SR-5.2(1)(2), §5.1, §6.4, RT-REL |
| Recovery LR-1…13 | SR-5.2(5) | only referenced segments are authority; referenced-and-broken → fail closed | H7, H8 | CP24 (recovery idempotent) | RT-S0 / RT-S2…S7 | M-S2…M-S7 (each LR case tolerated) | SR-5.2(4)(5)(6)(11), §6.7, Area 10 |

## 4. Self-audit (method and result)
- Script `v7check.py` (structural + cross-reference + order strings + LR presence + stale phrases + E7b/IPC gating). Output:
```
[1] structural: 49 SR blocks checked
[2] mutation rows: 68
[2] BLOCKERs: ['Q1', 'Q5', 'Q6', 'Q7', 'Q8b', 'Q9', 'Q11', 'Q12', 'Q14', 'Q15', 'Q16', 'Q17', 'Q18', 'Q19', 'Q20'] (15)
[3] crash rows: 38; §6.7 rows: 56
FAILS: none
```
  First run flagged 3 expected v6-specific checks and, after adaptation, 6 regex misses and stale `CP15-0` / "deleted" references in CP15-1…3; fixed and re-run. Script results are **not** semantic evidence.
- Manual checks (DOCUMENT PASS): no production path to anomaly retry (V7-1); serialization starts before S0a and ends at S6b (V7-2); every committed reference requires a durable, verified segment (V7-3); EFE atomicity (V7-5); non-weakening (V7-6). See v7 §13.4.
- Reviewer: the authoring agent only. **Independent review required.**

## 5. Test / mutation status
Tests run: **NOT RUN** (0). Mutations run: **NOT RUN** (0). KILLED: **none**. All new items (RT-A9-P…RT-A13, RT-C16-0…8, RT-S0…S7, M-A9…A13, M-C15…C19, M-S1…S7) are TEST_SPECIFIED only.

## 6. Remaining blockers
Q1, Q5, Q6, Q7, Q8b, Q9, Q11, Q12, Q14, Q15, Q16, Q17, Q18, Q19, Q20 (15). Open document items: EFE-8 post-commit conflict; DOC-G1, DOC-G3, DOC-G4.

## 7. Scope confirmation
No source code, test code or runtime changed; no test or mutation executed; no commit, push, PR, merge, deploy; no provider, key or system configuration changed. Executed: `sha256sum`, `stat`, `diff`, Python edit/check scripts on documents.
