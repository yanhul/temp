# AIOS R5c — L6 Verifier Isolation: Security Specification v9 (design only)

| Field | Value |
|---|---|
| Document | `R5c_L6_VERIFIER_ISOLATION_SPEC_v9.md` |
| Supersedes | v8 `R5c_L6_VERIFIER_ISOLATION_SPEC_v8.md`, v7 `R5c_L6_VERIFIER_ISOLATION_SPEC_v7.md`, v6 `R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md`, v5 `R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md`, v4 `R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md`, v3 `R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md`, v2 `R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md` and v1 `R5c_L6_VERIFIER_ISOLATION_SPEC.md`. All eight are preserved byte-for-byte. |
| v1 SHA256 | `7bfb6dc04cc341e180f813f3c55738449a2ba84cfe9b3667d04d45bacc62ffa9` |
| v2 SHA256 | `c07a37ceac7eb61828f903b9453e5242088d7b78198c3da0636f9c260d7e1983` |
| v3 SHA256 | `ea75ea56116550204eacf2f9a24be43d3edf627571ffa046c294fe2219fda249` |
| v4 SHA256 | `3de12763a18a5facf1e9ac65b8864eccf8e7e62c12de9a91b88ffc4693d5a93f` |
| v5–v8 SHA256 | Computed from the files in `R5c_v9_HASH_REPORT.md` (`sha256sum`, before and after editing). |
| v9 SHA256 | `R5c_v9_HASH_REPORT.md` and `SHA256SUMS.v9`. |
| Companion deliverables | `R5c_v9_AUDIT_REPORT.md`, `R5c_v9_HASH_REPORT.md`, `SHA256SUMS.v9` (earlier companions unchanged) |
| Baseline code | yanhul/AIOS `665e73a` plus the uncommitted R5b patch (`r5b_fix_vs_665e73a.diff`, sha256 `dbd6da9f…c8efd`) |
| Threat-input source | `yanhul/aios-security-evidence` → `20261205-r5b-round2-review/` |
| Scope | Design only. No AIOS source, test, workflow, configuration or evidence was changed. Nothing was committed, pushed, deployed or uploaded. No provider or Gateway operation was executed. |
| Status of every requirement | **DESIGN / NOT VERIFIED** unless a row explicitly cites saved evidence |

**Overall verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.** There is still no independently enforceable trust boundary
between the untrusted worker and the L6 verifier. Specifying a requirement in this document closes nothing.

Status vocabulary:
- **OPEN**: reproduced on, or a gap in, the current code.
- **HOLDING**: the attack fails on the current code, according to the cited log.
- **FIXED AT API LEVEL**: an explicit parameter was removed; the fix does not resist tampering inside the process.
- **DESIGN / NOT VERIFIED**: specified only.
- **OBSOLETE / NOT APPLICABLE (v2+ design)**: the targeted path does not exist in a conformant design. This never means KILLED.
- **DESIGN THREAT**: a threat derived during design review. It has not been reproduced and has no evidence.
- **BLOCKER**: an unresolved question that affects security. It is listed in the §9 gate.
- **RESOLVED BY DECISION**: a design decision recorded here. It is still DESIGN / NOT VERIFIED.
- *(v6)* **DISABLED**: a function the design forbids until a named BLOCKER closes. Any request for it is refused fail-closed.
- *(v6)* **TRACEABILITY_GAP**: a link in the finding → … → closure chain that the sources do not define. It is recorded, not filled by assumption.
- *(v6)* PASS in this document always names its level: **PASS (document)** means a document check found no defect. There is no test-level or implementation-level PASS anywhere in R5c.

---

## 0. Changelog

### 0.-4 v8 → v9 (single item: crash window CP15-6a/6b)

| # | Review finding (v8 location) | v9 change | Sections |
|---|---|---|---|
| K-01 | SV-6 verified a segment already in `committed/` and SV-9 could start serving without re-establishing directory durability. After a crash between S6a and S6b the rename may be visible but not durable, so serving could release outcomes that depend on a segment whose directory entry a later power loss could still revert | New step **SV-6b**: after SV-6 (either branch: segment found in `committed/`, or finalised from `pending/` via LR-4), fsync `committed/` and `pending/` before SV-7. Applies whether or not a crash occurred. Any fsync failure → `CLOCK_STATE_UNAVAILABLE`; the committed base is not initialised; nothing is served. RT-S12, M-S12; CP15-6a/6b and §6.7 H7 updated. No IPC impact (startup-internal) | SR-5.2(4a), §5.1, §6.7, SR-M.3 |

Nothing else changed. No test or mutation was run.

### 0.-3 v7 → v8 (small remediation from independent review of v7; four items only)

| # | Review finding (v7 location) | v8 change | Sections |
|---|---|---|---|
| J-01 | Q19 **ordering defect**: SR-5.2(4) required the `committed/` chain to equal `current.ledger_head_digest` before LR-4 could finalise a segment left in `pending/` after a crash between S6 and S6a, so a committed transaction could block startup | SR-5.2(4) replaced by an ordered startup procedure SV-1…SV-9: read and verify `current` (and anchor, with Tier-A adoption) → verify the committed chain up to `s−1` → locate the referenced segment `s` → finalise it from `pending/` only on exact `txid`, digest, header and chain match (LR-4) → only then the full-chain check (LR-1) → quarantine → serve. Genesis head `H_0` defined | SR-5.2(4)(11) |
| J-02 | HWM digest was recursive in appearance (`d = digest(R)`) | Payload / digest / seal separated: `d = SHA-256("aios.hwm.record.v1" ‖ canonical(payload))`; payload excludes `d` and the seal; segment digest likewise excludes itself | SR-5.2(1)(2) |
| J-03 | S6a "create-exclusive rename" had no OS primitive; directory creation and durability undefined | S6a requires an atomic no-replace rename primitive (e.g. Linux `renameat2(RENAME_NOREPLACE)`); link+unlink is **not** allowed (its crash state is LR-6); a platform without such a primitive is non-conformant (Q16). Store directories are created only at K_A provisioning, with mode, owner and parent fsync; missing or wrong directories at startup → fail closed (LR-14) | SR-5.2(2)(11), §6.7 H1 |
| J-04 | Q18-A: EFE signature check and revocation decision were not bound to one manifest version | The transaction pins manifest version `m` at L (manifest loads are serialized, so `m` is immutable until S6b); signature, purpose, revocation and expiry are evaluated **inside** the serializer under `m`; the outside check is only a pre-filter; `m` is recorded in the EFE use record | SR-7.2 EFE-7, atomic steps |
| J-05 | Q18-B / Q18-C | EFE-5/6 rely on the resource's own signatures: R-EFE-RES has no independent mechanism → explicit Q18 closure condition. EFE-8 post-commit protocol stated **BLOCKED**; while EFE-8 is open `efe_enabled` must stay false even under a scoped lift | SR-7.2, §11 Q18, §9 item 13 |

Nothing else changed. No test or mutation was run.

### 0.-2 v6 → v7 (Q18 / Q19 / Q20 design; scope limited to these three)

v7 specifies designs for Q18, Q19 and Q20. **Specifying a design closes no BLOCKER**: Q18, Q19 and Q20 stay BLOCKER until implementation evidence and independent review exist (§9 item 10). No source, test, runtime, provider, key or remote state was touched.

| # | Finding (v6 location) | v7 change | Sections |
|---|---|---|---|
| H-01 | Q18: EFE-1/EFE-2 did not define the issuer's trust boundary; independence covered W and G only (v6 SR-7.2 EFE table rows EFE-1, EFE-2) | EFE trust boundary: issuer custody domain must differ from W, G, S, V, every provider with execution or attestation capability for the protected resource, and the resource authority itself; independence evidenced by §4 references in the manifest; trust anchor = K_A manifest entry `purpose = efe`, `efe_for = [resource_id]`; Ed25519 over canonical bytes with type tag `aios.efe.v1`; EFE-6 bound to a separate resource-signed refusal record. Issuer **identity** remains an owner decision (Q18) | SR-7.2 |
| H-02 | Q18: EFE-4 "single use" had no atomic rule; verify / consume / `RETRY_PREPARED` could be separate steps (v6 SR-7.2 EFE-4; §5 had no EFE operation, DOC-G2) | `request_retry_with_efe` (DISABLED): verification is pure; one serialized commit (SR-5.2) inserts the EFE use record (unique `efe_id`), the per-anomaly-permit replacement record (unique `permit_id`) and `UNKNOWN → RETRY_PREPARED`. No reservation state exists, so there is no crash window between reserve and consume. CP22, mutants M-A9…M-A12 | SR-7.2, §5, §5.1, §6.7 E7b, SR-M.3 |
| H-03 | Q20: P1 covered S1…S6 only; mechanism undefined (v6 SR-5.2(2) "Commit serialization — BLOCKED") | One commit serializer per V process, critical section from **reading the committed base (before S0a)** to **S6b**; the base `(e, s, d_s, H_s)` is read inside it; object CAS checked inside it; per-store exclusive lock held for the process lifetime; abort before S0a is clean; any failure after S0a is fail-stop (`CLOCK_STATE_UNAVAILABLE`, restart recovery). RT-C16-0…8, M-C15…M-C19 | SR-5.2(2)(12), §5.1, §6.7, SR-M.3 |
| H-04 | Q19: S0 undefined (v6 SR-5.2(2) "S0 is under-specified") | S0 = S0a create-exclusive `pending/seg.<e>.<s+1>.<txid>` (0600, UID_v) → S0b write canonical bytes → S0c fsync file → S0d fsync directory. Segment digest and ledger-head chain defined; HWM record binds `txid` and `segment_digest`. Post-commit S6a rename to `committed/seg.<e>.<s+1>` → S6b fsync both directories; release only after S6b | SR-5.2(1)(2)(11) |
| H-05 | Q19: recovery for missing / orphan / truncated / corrupt / duplicate segments, leftover temps, HWM referencing a missing segment was undefined (v6 SR-5.2(5) single discard rule) | Startup recovery table SR-5.2(11) (cases LR-1…LR-12): only segments referenced by committed state are authority; unreferenced pending files are quarantined, never parsed as authority and never deleted automatically; every ambiguous, missing or corrupt referenced state fails closed | SR-5.2(4)(5)(6)(11), §5.1, §6.7 H7–H8 |
| H-06 | Release point | Release (S7) only after S6b in both tiers (was after S6) | SR-5.2(2), RT-REL, CP15-* |
| H-07 | Registers | §5.1 CP15-0a…0d, CP15-6a/6b, CP22–CP24; §6.7 E7b, H2 rewritten, H7, H8; SR-M.3 M-A9…A12, M-C15…C19, M-S1…S7; §11 Q18–Q20 text; §9 item 12; §13.4 self-audit | as listed |

### 0.-1 v5 → v6 (F-01 / F-03 / F-06 remediation; this is the `R5c_v6_CHANGELOG`)

v6 changes design text only. No source, test, runtime, provider, key or remote state was touched; nothing was executed except document checks and `sha256sum`. Two new BLOCKERs (Q19, Q20) were added; none was removed.

| # | Finding | v5 defect found | v6 change | Sections |
|---|---|---|---|---|
| G-01 | F-01 | §6.2 note "a replacement permit is created only after `NOT_CONSUMED_FINAL`" contradicted SR-7.2(c), which allowed a replacement after `CONSUMED_ANOMALY` + EFE | Two independent replacement bases, stated identically in SR-6.2, SR-6.4, SR-7.2, §6.2, §6.7: (i) `NOT_CONSUMED_FINAL`; (ii) `CONSUMED_ANOMALY` + verified EFE (**DISABLED**, Q18). An anomaly permit never becomes `NOT_CONSUMED_FINAL` | SR-6.2, SR-6.4, SR-7.2, §6.2, §6.7 |
| G-02 | F-01 | SR-7.2(b) "final signed status" was ambiguous: `CONSUMED_ANOMALY` is final for consumption | (b) now lists the exact statuses that satisfy it; `CONSUMED_ANOMALY` satisfies (b) only together with (c) | SR-7.2 |
| G-03 | F-01 | EFE had no contract | EFE contract EFE-1…EFE-8 (issuer/trust anchor, independence from W **and** G, binding, anti-replay, scope, future non-execution, revocation/expiry, conflict). Every element NOT SPECIFIED → Q18 BLOCKER. No IPC accepts EFE (`TRACEABILITY_GAP` recorded). Admin review, timeout, absent receipt and G's consumption record are explicitly not EFE | SR-7.2(c), §5, §11 Q18 |
| G-04 | F-01 | Effect and permit machines disagreed: SR-6.1 sends the effect to `UNKNOWN` on anomaly, but §6.1 had no edge from `RETRY_PREPARED` | Effect edge E10 `RETRY_PREPARED → UNKNOWN` on anomaly; E11 `RETRY_PREPARED` stays on `NOT_CONSUMED_FINAL`. SR-6.3 wording "effect stays `UNKNOWN`" corrected to "the effect is not advanced", which is the same restriction | §6.1, §6.7, SR-6.3 |
| G-05 | F-01 | Full vs scoped lift not distinguished | §9 items 11 and 13: full lift requires Q18; a scoped lift must list enabled and locked functions and always locks anomaly retry/replacement while Q18 is open | §9 |
| G-06 | F-03 | `release_permit` mixed the first release and the R1 retransmission, so an R1 condition could be read onto the first release | Split: `release_permit` (ISSUED only, no mode condition) and `retransmit_permit` (RECONCILING + R1 + R1 enabled). Exact precondition table in SR-6.2 | §5, SR-6.2, SR-6.4, §6.2 |
| G-07 | F-03 | Episode opening was not stated atomic; R1/R2 could be set while disabled | `RECONCILING` + `episode_id` + `recovery_mode = NONE` in one commit; `set_recovery_mode(R1|R2)` refused (`RECOVERY_MODE_DISABLED`) unless the manifest records evidenced G-SU for that mode (Q1) | SR-6.4, §5, CP21 |
| G-08 | F-06 | RT-C-ORD required S4 for Tier-L | Tier-specific order; Tier-L has no S4 | SR-5.2, SR-M.3 |
| G-09 | F-06 | Temp adoption checked `prev_digest` and ledger head in text but had no mutants | M-C13/RT-C4e, M-C14/RT-C4f with positive control RT-C4-P | SR-5.2, SR-M.3 |
| G-10 | F-06 | RT-C4a had two different expected outcomes; caller reason and internal diagnostic were mixed (`HWM_GENERATION_INVALID` vs `CLOCK_STATE_UNAVAILABLE`) | RT-C4a split into a1/a2. Caller result is always `status=UNAVAILABLE, reason_code=CLOCK_STATE_UNAVAILABLE`; internal diagnostics are separate codes (SR-5.2 table) | SR-5.2, SR-M.3 |
| G-11 | F-06 | **Numbering defect:** v5 M-C11 cited RT-C15-7 for the S5–S6 window, but CP15-7 is S6–S7 (S5–S6 is CP15-6) | RT-C15-k ↔ CP15-k kept. The S5–S6 window is RT-C15-6. New RT-REL asserts `release_count = 0` at S5 and S6 completion, in the same run, before any restart. RT-C15-6 and RT-C15-7 also assert `release_count = 0` at the crash instant | SR-5.2, SR-M.3 |
| G-12 | F-06 | S0 pending segment is not specified (naming, mode, encoding, prev-head binding, directory fsync, missing/corrupt/duplicate handling) | **BLOCKED: Q19 (new).** Missing content listed; no semantics invented | SR-5.2, §11 |
| G-13 | F-06 | No serialization of HWM commits is specified (SR-2.3 CAS is per object; HWM `seq` is global) | **BLOCKED: Q20 (new).** Required properties and RT-C16-0…3 specified; mechanism not invented | SR-5.2, §11, SR-M.3 |
| G-14 | all | Mutation table lacked a positive-control column for most rows | Table rebuilt: every mutation has killing test, expected result (state / caller status / reason), positive control and execution status. One row (M-P2) has no possible positive control while Q15 is open: marked BLOCKED | SR-M.3 |
| G-15 | all | Transitions lacked precondition, commit point, postcondition and failure behaviour; external actions were not registered | New §6.7 transition tables (effect, permit, clock, HWM, lease, G) and §5.3 external-action register | §5.3, §6.7 |
| G-16 | all | SR-2.8 adversarial range stopped at CP18 | Extended to CP1–CP21 including CP15-0…8 | SR-2.8 |

### 0.0 v4 → v5 (consistency remediation)

v5 changes design text only. It produces no evidence, closes no finding, and changes no verdict. One new BLOCKER (Q18) is added; no BLOCKER is removed.

| # | Finding | Change | Sections |
|---|---|---|---|
| F-01 | P0-1 `CONSUMED_ANOMALY` could enable an unsafe retry | `CONSUMED_ANOMALY` is terminal **for consumption only** and never counts as a "final status" for retry. Retry after an anomaly additionally needs execution-final evidence (EFE) or a separately specified recovery protocol (Q18, new BLOCKER). Otherwise UNKNOWN persists and new permits for the attempt are refused. Applies to both reasons. No mapping from an anomaly. | SR-4.7(a2), SR-6.1, SR-6.2, SR-7.2, Area 10, §5, §6.0–6.2, §11 Q3/Q13/Q18, DT-8 |
| F-02 | P0-2 M-C4 conflated unauthorized fallback with valid Tier-A recovery | Archives never auto-selected. No Tier-A → no automatic adoption of temp or archive. Tier-A → temp adopted only on an exact (digest, epoch, seq) anchor attestation. M-C4 now targets only unauthorized fallback, with a positive control RT-C4-P that must pass on the unmutated implementation. | SR-5.2, SR-5.6, §6.4, CP15/CP17, SR-M.3 |
| F-03 | P0-3 recovery mode not durable | `recovery_mode ∈ {NONE, R1, R2, R3}` persisted by CAS before the first external recovery action, immutable until a verified G-signed final status, no R1↔R2 switch, conflicting requests refused with zero external calls, concurrent workers serialized by `state_version`. | SR-6.4, §5, CP6, CP10, §6.2, DT-9 |
| F-04 | P1-1 R1 implied the reconciliation episode had ended | Permit authority state is separated from the transport counter `tx_count`. R1 keeps the permit in `RECONCILING` (same `episode_id`); there is no `RECONCILING → SENT` edge. UNKNOWN and the no-new-permit rule hold throughout. `SENT(n)` notation replaced by `SENT` + `tx_count`. | SR-6.2, SR-6.3, SR-6.4, §5, §6.0, §6.2, CP6 |
| F-05 | P1-2 G consumption time not authenticated | G-SU-1 extended (G-SU-1a…1e): G-owned trusted clock, atomic consumption record committed before execution, no caller-supplied time, receipt bound to the record digest and G log sequence, fail closed on an untrusted G clock. V adds clock-free plausibility checks (`consumed_at ≥ issued_at`, per-G log-order regression). RT-G7 restated with explicit T. Residual R-GCLK-1 stated. | SR-4.6, SR-6.1, §6.6, SR-M.3, DT-10 |
| F-06 | P1-3 HWM recovery protocol incomplete | Exact commit order S0–S7 and a crash outcome for every step (CP15-0…CP15-8, replacing CP15 and CP17), Tier-A and Tier-L separately. | SR-5.2(2), SR-5.6, §5.1, §6.4 |
| F-07 | P1-4 OS-boundary evidence too weak | §4 rows 3, 6, 8 rewritten: POSIX ACL and default ACL, every ancestor directory, runtime-derived interpreter/loader/import closure, reachability of each helper and socket from UID_w. SR-1.5 cannot be reported PASS from UID checks. | §4, SR-1.5 |
| F-08 | P1-5 mutation matrix incomplete | Added M-A1…A4, M-R1…R4, M-G12…G14, M-C4 (rewritten), M-C8…C12 with exact killing tests, positive controls and reason codes. | SR-M.3, §3.1 |
| F-09 | Cross-reference | New §1.1 finding → requirement → test table. | §1.1 |
| F-10 | Self-audit | New §13.2: five separate categories (structure, cross-reference, state machine, mutation specification, executed evidence) with method and PASS / FAIL / BLOCKED. | §13.2 |

### 0.1 v3 → v4

v4 is a completeness and consistency revision. It produces no evidence, resolves no BLOCKER, and changes no verdict.

| # | Correction | Change | Sections |
|---|---|---|---|
| E-01 | v3 A-8 known gap | Every SR now carries explicit Positive, Adversarial, Evidence and Close lines (template in §3). Added to SR-1.5, 2.1–2.5, 3.1–3.4, 4.1–4.5, 4.7, 5.1, 5.4, 8.1, 9.1–9.4, 10.1, M.1–M.3. Existing lines were kept; nothing was removed or relaxed. | §3 |
| E-02 | v3 self-audit A-8 was inaccurate | v3 A-8 said every new or changed SR had an Evidence line. SR-7.2, SR-7.3 and SR-7.4 had none. Evidence lines added. Recorded as a v3 self-audit error, not hidden. | SR-7.2–7.4, §13 |
| E-03 | SR-1.2 vs KO-3 inconsistency | v3 added K_V lease to KO-3 and §2.2 but SR-1.2 still listed only K_V decision and K_V seal. SR-1.2 now includes K_V lease, so the (key × non-owner) matrix covers it. Strengthening. | SR-1.2 |
| E-04 | SR-3.4 vs §9 item 5 inconsistency | SR-3.4 closed on KO-1…KO-4; §9 item 5 and P0-e require KO-1…KO-5. SR-3.4 now requires KO-1…KO-5 and a `custody_domain` column. Strengthening. | SR-3.4 |
| E-05 | Blocker actionability | New §11.1 decision-request sheet: for each of the 12 BLOCKERs, the exact owner input, the evidence that would close it, and a **non-adopted** draft default where one is reasonable. Every draft is labelled DRAFT / NOT ADOPTED; no BLOCKER changes status. | §11.1 |
| E-06 | Self-audit | §13 re-run by script over every SR block (template completeness) plus cross-reference checks; results recorded with method. | §13 |

### 0.2 v2 → v3

| # | Correction | Change | Sections |
|---|---|---|---|
| D-01 | P0-1 HWM generations | Exactly one committed HWM generation, committed by atomic rename. **Automatic fallback to an older or archived generation is removed**; an older generation may be used only with proof from an independent anchor. The behaviour is specified for crashes, torn writes, missing or corrupt generations, sequence gaps and backup restore. The B3 scope is stated precisely: a local seal does **not** prevent replay of an older valid record. Q12 → a two-tier decision; it stays a BLOCKER. | SR-5.2, SR-5.6 (new), §6.4, §11 |
| D-02 | P0-2 effective time | Single authoritative `effective_now = max(L, H, c)`, combining the monotonic clock with a wall-clock drift check. HWM is committed **atomically with every expiry-sensitive decision, including rejections**, and no outcome is released before that commit. A rollback within tolerance cannot revive a credential that was durably decided as expired. The bounded residual R-CLK-1 is stated. | SR-5.3, SR-5.5, SR-5.7 (new), §6.3 |
| D-03 | P0-3 CP6 / tombstone | Gateway outcome vocabulary: `CONSUMED`, `NOT_CONSUMED_FINAL`, `NOT_SEEN_NONFINAL`, `PENDING_NONFINAL`. A Gateway contract G-SU-1…6 is required. The same permit_id may be retransmitted **only if G-SU is established by evidence**. An explicit tombstone request is the preferred way to reach finality. Otherwise the permit stays `RECONCILING`. A tombstoned permit is never retransmitted. No new permit for an attempt while that attempt is ambiguous. | SR-4.6, SR-6.3, SR-6.4 (new), §5.1, §6.2, §6.6 |
| D-04 | P0-4 W = provider | Independence classes IND-0 and IND-1 are derived from the admin-attested custody domain. An IND-0 (self-asserted) receipt is recorded as a claim only and never drives an `OBSERVED_*` transition or promotion. Promotion requires independent verification (SR-7.4), whose mechanism is unspecified (Q15), so promotion is **BLOCKED**. Q11 is a mandatory gate blocker. | SR-7.2, SR-7.3 (new), SR-7.4 (new), §6.1, §9 |
| D-05 | P1-5 dispatch | V-issued **dispatch lease** signed with K_V lease. It binds effect, contract, provider, attempt, fence, request digest, policy, manifest and expiry. Specified: release only after durable commit, provider-side single use, unsolicited and duplicate execution detection, timeout and revocation reconciliation, and no in-process fallback. | SR-2.7 (new), §2.2, §5, §6.5 |
| D-06 | Audit 1 | SR-5.4(f): `expires_at > issued_at` is required. A zero or negative lifetime is rejected. | SR-5.4 |
| D-07 | Audit 2 | First-seen records: insert-if-absent in the same atomic commit as the decision; serialized concurrent first presentation; `CREDENTIAL_ID_CONFLICT` on a digest mismatch; garbage collection only after a durable expiry. | SR-5.8 (new) |
| D-08 | Audit 3 | Status glossary (§6.0). Every table and state machine was aligned to it. `CONSUMED_UNDER_REVOKED_KEY` became a reason code of `CONSUMED_ANOMALY`. | §6.0 and throughout |
| D-09 | Audit 4/5 | Consolidated release-after-durable invariant. Crash table extended to CP1–CP18. | SR-2.8 (new), §5.1 |
| D-10 | Audit 6 | Q table: Q2, Q3, Q4 (V side), Q8a, Q10 and Q13 resolved by decision. Q1, Q5, Q6, Q7, Q8b, Q9, Q11 and Q12 kept as BLOCKERs. New BLOCKERs Q14–Q17. No Gateway or platform capability is assumed. | §11 |
| D-11 | Audit 7 | §9 gate lists every BLOCKER, the HWM tier decision, CP6 finality and the promotion block. | §9, §14 |
| D-12 | Audit 8 | New invariants have tests and close criteria. SR-M.3 extended with M-G9…G11, M-C4…C7, M-T2, M-P1/P2 and M-L1…L3. | §3, SR-M.3 |
| D-13 | Audit 9 | X06 and X10 statuses unchanged: OPEN, and the X10 v2+ disposition stays OBSOLETE. Neither is reported as KILLED. | §1, SR-M.1, SR-M.2 |
| D-14 | Audit 10 | No requirement was weakened. Strengthened: SR-5.2 (no generation fallback), CP6 (a retransmission now requires proven G-SU; v2 allowed it after a G "unknown" response), and SR-7.2 (IND-1 plus a lease are required). | §13 |
| D-15 | Mapping | Threat-to-requirement mapping updated. Derived design threats DT-1…DT-7 added. | §1 |

### 0.3 v1 → v2
Unchanged; see v2 §0 (C-01…C-13).

---

## 1. Threat inputs and threat-to-requirement mapping (statuses unchanged: no new evidence)

| ID | Recorded outcome | Status on R5b code | v3 requirements |
|---|---|---|---|
| Pi-A1 | retry-auth `now=` removed; real clock: expired | FIXED AT API LEVEL | SR-2.2, SR-5.1, SR-5.7 |
| Pi-A2 | provider-receipt `now=` removed | FIXED AT API LEVEL | SR-2.2, SR-5.1, SR-5.7 |
| Pi-A3a | expired permit rejected before Gateway I/O | FIXED AT API LEVEL | SR-5.3, SR-5.7, SR-6.1–6.4 |
| Pi-A3b | `now=` removed at adapter and mapping | FIXED AT API LEVEL | SR-2.2 |
| Pi-A4 | other UID: public readable, secret EACCES | HOLDING (other-UID case only) | SR-1.5 |
| Pi-A4b | same-UID reader mints a retry authorization | OPEN | SR-1.2, SR-3.1 |
| Pi-A5 | unpinned TRY keyring rejected | FIXED AT API LEVEL | SR-2.2, SR-4.1 |
| N1 | in-process clock replacement revives an authorization | OPEN | SR-1.1, SR-5.1, SR-5.7 |
| N2 | loader monkeypatch accepts the attacker's issuer | OPEN | SR-1.1 |
| N3 | anchor path + owner swap accepts a worker-signed permit | OPEN | SR-1.1, SR-4.1 |
| N4 | +59 s forward date extends a permit's life | OPEN | SR-5.4, SR-5.8 |
| N4c | issuer-chosen 86 400 s TTL | OPEN | SR-5.4(b) |
| N5 | clock rollback revives an expired permit | OPEN | SR-5.2, SR-5.3, SR-5.6, SR-5.7 |
| N6 | consumed at G, AIOS mapping refused → UNKNOWN | OPEN | SR-6.1, SR-6.3, SR-6.4 |
| N7 | invalid clock values fail closed | HOLDING | SR-5.1, SR-5.7 |
| N8 | `time.time` patched before import | OPEN | SR-1.1, SR-5.1 |
| N9 | worker-chosen attestation env secret | OPEN | SR-3.1, SR-3.4 (Q7 BLOCKER) |
| N10 | `gate_promotion` caller/env secret | OPEN | SR-3.1, SR-3.4, SR-7.4 (Q7, Q15 BLOCKERs) |
| N11 | key file owner / symlink / TOCTOU | OPEN | SR-1.2, SR-3.3 |
| X06 | TRY TTL-bound mutant survived (**chat only, not saved**) | OPEN | SR-M.1 |
| X10 | mapping clock-error mutant survived (**chat only, not saved**) | OPEN on R5b; OBSOLETE / NOT APPLICABLE (v2+ design) | SR-M.2, SR-M.3 |

Derived design threats (DESIGN THREAT: not reproduced, no evidence):

| ID | Threat | v3 requirements |
|---|---|---|
| DT-1 | An older, validly sealed HWM generation is selected (fallback, replay, backup or snapshot restore), rolling back time | SR-5.2, SR-5.6 (Q12 BLOCKER) |
| DT-2 | A stale HWM after restart, or a tolerated rollback, revives a credential decided expired | SR-5.3, SR-5.7 |
| DT-3 | A late or duplicate permit delivery after `NOT_SEEN_NONFINAL` causes double consumption | SR-6.3, SR-6.4 (Q1 BLOCKER) |
| DT-4 | A self-asserted receipt (W = provider) is treated as independent evidence | SR-7.3, SR-7.4 (Q11, Q15 BLOCKERs) |
| DT-5 | Unsolicited or duplicated provider execution without a V authorization | SR-2.7 (Q14 BLOCKER) |
| DT-6 | First-seen reset by replay, identifier collision, concurrency or garbage collection | SR-5.8 |
| DT-7 | A credential with zero or negative lifetime bypasses the TTL checks | SR-5.4(f) |
| DT-8 | *(v5)* A `CONSUMED_ANOMALY` permit is treated as a final status, so a retry or new permit re-executes an effect that G may already have executed | SR-6.1, SR-7.2(c) (Q18 BLOCKER) |
| DT-9 | *(v5)* Recovery-mode switch (R1↔R2), lost mode after a crash, or concurrent recovery workers produce a double consumption or contradictory finality | SR-6.4 (recovery mode) |
| DT-10 | *(v5)* G, or a holder of K_G, back-dates `consumed_at` so that a late consumption appears in-window | SR-4.6 G-SU-1a…1e, SR-6.1(5)(6) (Q1 BLOCKER); residual R-GCLK-1 |
| DT-11 | *(v5)* An unattested temp or archive HWM generation is adopted at startup (silent rollback or torn adoption) | SR-5.2(5)(6), SR-5.6 (Q12, Q16 BLOCKERs) |

Root cause (unchanged): the verifier's code, configuration, key set, clock and decision output are reachable by untrusted code.

### 1.1 Finding → requirement → test cross-reference (v5; v6 rows updated)

Every row is **DESIGN / NOT VERIFIED**: no listed test has been executed.

| Finding | Requirements | Tests (positive control first) | Mutations (killing test) | Blocked by |
|---|---|---|---|---|
| P0-1 / F-01 anomaly retry (DT-8) | SR-6.1(4), SR-6.2, SR-6.3, SR-7.2(b)(c) + EFE contract, SR-4.7(a2), Area 10, §5, §6.1 E7/E8/E10, §6.2 P7/P16 | RT-A0, RT-A6-P, RT-A8; RT-A1…RT-A7 | M-A1 (RT-A1), M-A2 (RT-A2), M-A3 (RT-A3), M-A4 (RT-A4), M-A5 (RT-A5), M-A6 (RT-A6), M-A7 (RT-A7) | Q18 (anomaly retry DISABLED), Q1 |
| P0-2 / F-06 M-C4 Tier-A semantics (DT-11) | SR-5.2(3)(5)(6) + result-code table, SR-5.6, §6.4, CP15-5 | RT-C0, RT-C4-P; RT-C4a1, RT-C4a2, RT-C4b, RT-C4c-1, RT-C4c-2, RT-C4d, RT-C4e, RT-C4f | M-C4 (RT-C4a1, RT-C4a2, RT-C4b), M-C8 (RT-C4c-1/2), M-C9 (RT-C4d), M-C10 (RT-C4-P), M-C13 (RT-C4e), M-C14 (RT-C4f) | Q12, Q16, Q19 |
| P0-3 / F-03 durable recovery mode (DT-9) | SR-6.2 table, SR-6.4 recovery mode 1–8, §5 `release_permit` / `retransmit_permit` / `set_recovery_mode`, §6.2 P9–P13, CP6, CP10, CP19, CP21 | RT-R0, RT-R5, RT-R7-P; RT-R1…RT-R4, RT-R6, RT-R7, RT-R8 | M-R1 (RT-R1), M-R2 (RT-R2), M-R3 (RT-R3), M-R4 (RT-R4), M-R5 (RT-R5), M-R6 (RT-R6), M-R7 (RT-R7), M-R8 (RT-R8) | Q1 (R1/R2 DISABLED) |
| P1-1 R1 within episode | SR-6.2, SR-6.3, SR-6.4 R1, §6.2 P12 | RT-G12-P; RT-G12 | M-G12 (RT-G12) | Q1 |
| P1-2 G consumption time (DT-10) | SR-4.6 G-SU-1a…1e, SR-6.1(4)–(6), §6.6 | RT-G7, RT-G8-P; RT-G8, RT-G13a, RT-G13b, RT-G13c | M-G7 (RT-G7), M-G8 (RT-G8), M-G13 (RT-G13a), M-G14 (RT-G13b), M-G15 (RT-G13c) | Q1 (all G-side tests) |
| P1-3 / F-06 HWM recovery protocol | SR-5.2(2) tier order + Q19/Q20 notes, SR-5.6, §5.1 CP15-0…8, §6.4, §6.7 H1–H6 | RT-C15-8, RT-C16-0; RT-C15-0…7, RT-REL, RT-C-ORD-A, RT-C-ORD-L, RT-C16-1…3 | M-C11 (RT-REL; also RT-C15-6), M-C12 (RT-C-ORD-A/L), M-C15 (RT-C16-1) | Q12, Q16, Q19, Q20 |
| P1-4 OS-boundary evidence | SR-1.5, §4 rows 3, 6, 8 | §4 adversarial column | — | Q8b |
| P1-5 mutation completeness | SR-M.3 | as above | as above | — |

---

## 2. Why Ed25519 alone is insufficient; component diagram; key ownership

### 2.1 Ed25519 does not protect a verifier that runs worker code

Ed25519 controls **who can create** a valid signature. It does not control **whether verification ran, with which keys,
at what time, or whether the result was honoured.** Code running in the verifier's process or UID controls each of these:

1. **Verify function.** The code can rebind `verify` / `check_pinned_permit` (N2 class).
2. **Key set.** The code can repoint the anchor or the owner allowlist and insert its own public key. Verification then succeeds
   cryptographically on a forged permit (N3).
3. **Clock.** Ed25519 signs `expires_at`, but it cannot report the current time (N1, N8).
4. **Outcome.** The code can skip verification and write committed state directly, if the store is writable by it.
5. **Private key.** The code can read a co-located signing key (Pi-A4b for HMAC; N11 for Ed25519 key files).

Ed25519 removes the HMAC property that "whoever can verify can mint". It is necessary but not sufficient. Sufficiency
needs OS or hardware isolation (§4) plus sole write authority over state (SR-1.3).

### 2.2 Key ownership matrix

| Key | Private key owner (sole reader/user) | Signs | Public key held by | Never readable/usable by |
|---|---|---|---|---|
| K_A anchor root | A (admin domain, offline) | Manifests, HWM reset / epoch records, admin commands | V, S, G (immutable config) | W, V, S, G, providers |
| K_V decision | **V only** | Decision receipts (SR-2.4), contract-authority attestations, tombstone requests to G | consumers, S, G | W, S, G, providers |
| K_V lease | **V only** | Dispatch leases (SR-2.7) | providers, V | W, S, G, providers (private part) |
| K_V seal (optional, symmetric) | **V only** (producer = verifier = V) | Integrity of V's own records | nobody else | everyone except V |
| K_S permit/approval | **S only** | Gateway retry permits, retry approvals | V, G | W, V, G, providers |
| K_G acceptance | **G only** | Gateway status receipts (§6.6) | V | W, V, S |
| K_P(provider) | **the provider principal only** | Provider receipts | V | W *unless W is the provider* (then IND-0, SR-7.3), V, S, G |
| K_TRY | **the TRY worker principal only** | TRY operation receipts | V | W, V, S, G |
| K_E evidence | evidence-producing principal (Q7 BLOCKER) | Evidence attestations | V | W, V |

Rules:
- **KO-1.** No principal other than the owner may read or use a private key.
- **KO-2.** W owns no private key.
- **KO-3.** V owns only K_V decision, K_V lease and K_V seal, and otherwise holds public keys.
- **KO-4.** No symmetric authority key is shared between principals.
- **KO-5.** Every provider and TRY key entry in the manifest carries an admin-attested `custody_domain`. V derives the independence class from it (SR-7.3). A key whose custody domain is W's domain, or is unknown, is IND-0. W cannot set or change `custody_domain`.

### 2.3 Component diagram

```
           ┌──────────────────── Admin domain A (offline / human) ─────────────────────┐
           │ K_A(priv)  signs: anchor manifest vN (public keys, purposes, TTL policy,    │
           │            revocations, not_after, prev_digest); HWM reset/epoch records    │
           └──────┬──────────────────────────────┬──────────────────────────┬──────────┘
                  │ manifest (signed; transport   │                          │ manifest
                  ▼  untrusted)                   ▼                          ▼
 ┌──── W: untrusted (UID_w) ────┐  IPC-1  ┌──── V: verifier (UID_v) ─────┐  IPC-2  ┌─── S: signer (UID_s) ───┐
 │ no private keys              │◄───────►│ K_V dec+lease(priv), K_V seal│◄───────►│ K_S(priv) only          │
 │ may: request / relay signed  │  OS-    │ public: K_A,K_S,K_G,K_P,K_TRY│ OS-     │ public: K_A, K_V        │
 │ artifacts / query            │  peer   │ trusted clock + HWM          │ peer    │ stamps own issued_at    │
 │ reads: public manifest,      │  auth   │ SOLE writer of L5 store      │ auth    │ signs only for valid    │
 │ own effects (read-only)      │         │ (B3)                         │         │ V decision receipts     │
 └──────────┬───────────────────┘         └──────┬──────────────┬────────┘         └─────────────────────────┘
            │ provider calls                     │ permit after │ local commit (V only)
            ▼ (untrusted output)                 │ SENT commit  ▼
 ┌─ Provider / TRY principal ─┐                  ▼           ┌─ L5 authority store ─┐
 │ K_P / K_TRY (priv) only    │      ┌──── G: Gateway (external) ────────┐    │ owner UID_v; no W    │
 │ signs receipts             │      │ K_G(priv) only; public: K_A, K_S  │    │ write/rename/delete  │
 └────────────────────────────┘      │ own clock; tombstones; manifest vN│    └──────────────────────┘
                                     │ signed status incl. manifest ver. │
                                     └───────────────────────────────────┘
```

Boundaries: **B1** W↔V, **B2** V↔S, **B3** V→L5 store, **B4** anchor signature (A), **B5** G (external, trusted only for
its signed statements). B1–B3 must be enforced by mechanisms that W cannot modify (§4).

---

## 3. Requirements

Per-requirement template: Threat · Invariant · Boundary · Positive test · Adversarial test · Evidence · Close · Status.
Every requirement below has **Status: DESIGN / NOT VERIFIED**.

### Area 1 — Process and UID separation

**SR-1.1 Verifier outside the worker's control domain.**
- Threat: N1, N2, N3, N8.
- Invariant:
  - No code originating from W executes in V. That covers imports, `.pth` files, `sitecustomize`, `PYTHONPATH`, env, `LD_PRELOAD`, bytecode caches and launchers.
  - W cannot ptrace, signal, write the memory of, or replace the code or config of V.
- Boundary: B1 (§4 rows 1–8).
- Positive: V starts from an immutable path, and W obtains correct decisions over IPC-1.
- Adversarial: re-target the N1, N2, N3 and N8 payloads from UID_w at V. Also run every §4 adversarial test.
- Evidence: §4 evidence column, plus V decision logs showing the forged inputs rejected.
- Close: every reproducer fails, and every §4 row for B1 is met, on a non-root run with two distinct non-root UIDs and an independent runner.

**SR-1.2 Private-key ownership (rewritten).**
- Threat: Pi-A4b, N11.
- Invariant: For every key in §2.2, **no principal other than the owning principal can read or use the private key.** W can read or use no private key. V can use only K_V decision, K_V lease and K_V seal (KO-3; v4 E-03). S can use only K_S. G can use only K_G. Each provider and TRY can use only its own key. No principal can choose which key file another principal loads.
- Boundary: B1, B2, and the owner's file ACL or non-exportable key store.
- Positive: each owner signs its own artifact type, and the corresponding verifier accepts it.
- Adversarial: for every (key, non-owner principal) pair, try to read the key, open it through a symlink or hard link, swap it during TOCTOU, or redirect the key path through env or config. Every attempt must be refused.
- Evidence: per-pair refusal log (pair, uid, errno), and the owner's post-open fstat record (dev, inode, uid, mode).
- Close: the full (key × non-owner) matrix is refused, including all three N11 sub-cases. The Pi-A4b reproducer is impossible because no shared secret exists.

**SR-1.3 Authority state is writable only by V.**
- Threat: W writes committed state directly.
- Invariant: only UID_v can create, modify, rename, delete or link entries in the authority store, the ledger, the HWM, first-seen records and permit records. W gets read access only through IPC-1 or a read-only view.
- Boundary: B3 (§4 rows 6–7).
- Positive: V commits; W queries.
- Adversarial: UID_w attempts write, rename, unlink, hard link, symlink planting, and directory replacement on every store path. Repeat through any shared volume.
- Evidence: an ACL audit listing every store path, plus errno logs.
- Close: the scripted ACL audit returns zero paths writable by W, and every adversarial attempt fails.

**SR-1.4 No in-process verification fallback.**
- Threat: downgrade when V is unavailable.
- Invariant: the production client contains no L6 decision code. The in-process library is test-only and cannot be enabled by any env variable, flag, argument or file that W controls.
- Boundary: the build and packaging of the client.
- Positive: the client speaks IPC-1 only.
- Adversarial: stop V, then set every env variable or flag that W controls. Dispatch must be impossible.
- Evidence: static symbol scan of the shipped client, plus the refusal log.
- Close: the scan returns zero hits, and the adversarial run leaves state unchanged.

**SR-1.5 OS enforcement is evidenced row by row (new).**
- Threat: an isolation claim based on a distinct UID alone.
- Invariant: every row of §4 has saved evidence, and the limitation of each row is stated.
- Boundary: B1–B3.
- Positive: for each §4 row, the legitimate operation of V and S (start, bind, commit, sign) succeeds under the enforced configuration.
- Adversarial: the adversarial-test column of every §4 row, run as UID_w.
- Evidence: the evidence column of every §4 row, each log with the SR-9.4 header, plus the stated limitation of the row.
- Close: every §4 row has an adversarial run log with an SR-9.4 header. **UID/GID evidence (row 1) alone never closes SR-1.5**; a report covering only some rows must name the rows and may not use PASS for SR-1.5 (v5 F-07).

### Area 2 — IPC, authentication, authorization, replay

**SR-2.1 OS-attested peer identity.**
- Invariant:
  - The principal of each connection is derived from an OS-attested credential captured at connect time.
  - Identity fields inside a message are ignored for authorization.
  - V creates the endpoint inside a directory that only V can write, so W cannot squat or replace it.
- Threat: N1, N2, N8 (spoofed caller identity).
- Positive: a connection from UID_w is mapped to principal W, and one from UID_v to principal V at S; each gets exactly its allowed operations.
- Adversarial: a `principal` field in the payload; pre-binding or replacing the endpoint (§4 row 5); W connecting to S directly.
- Evidence: connection log with the attested uid and the mapped principal.
- Close: all adversarial cases are refused and logged.

**SR-2.2 Closed operation allowlist and closed schemas.**
- Threat: Pi-A1, Pi-A2, Pi-A3, Pi-A5, N9, N10.
- Invariant: the per-operation field sets in §5 are exhaustive. Unknown fields, time overrides, keys, secrets, keyrings, paths, uid lists, signers, TTLs and policy fields are all rejected.
- Positive: one minimal, canonical, well-formed request per operation in §5 is accepted.
- Adversarial: an injection corpus applied to every operation, plus non-canonical JSON, duplicate keys, NaN/Infinity literals and oversized payloads.
- Evidence: the corpus file (with hash), and a per-case log (operation, case id, reason code, state digest before and after).
- Close: 100 % of the corpus is rejected, each case with a distinct reason code.

**SR-2.3 Idempotency, replay, CAS.**
- Invariant:
  - Every mutating request carries `request_id` (128-bit random) and `idempotency_key = H(op, effect_id, attempt_id, op-specific key)`.
  - V stores `(idempotency_key → request_digest, response)` atomically with the state change.
  - A repeat with the same digest returns the stored response.
  - A repeat with a different digest returns `CONFLICT`.
  - A wrong `expected_state_version` returns `STALE_VERSION`.
- Threat: replay and double-commit by W (Pi-A3, N5 class).
- Positive: a first request commits; a retry with the same digest returns the stored response byte-identical.
- Adversarial: N concurrent duplicates; a replay after the state has advanced; a replay with a modified payload.
- Evidence: ledger extract per idempotency key (commit count), and response digests of the first and repeated calls.
- Close: exactly one commit per key under concurrency, and the stored response is returned byte-identical.

**SR-2.4 Decision receipts.**
- Invariant: consumers trust a V decision only through a receipt signed with K_V decision. The receipt binds op, effect_id, attempt_id, state_version, decision, V-time and manifest version.
- Threat: W forges or replays V decisions to downstream consumers.
- Positive: a reference consumer accepts a fresh V receipt whose bindings match its context.
- Adversarial: a receipt crafted by W, a receipt for a different effect, a replayed old receipt, and a receipt signed with any other key.
- Evidence: reference-consumer log (case, key_id, binding compared, reason code).
- Close: all of them are rejected by a reference consumer.

**SR-2.5 V-bound identity: W cannot self-declare (new).**
- Threat: W asserts a provider, principal, attempt or contract that V never bound.
- Invariant:
  - V derives the actor principal from the OS-attested peer, through an admin-configured mapping.
  - V derives the provider, contract, permit, attempt_id, fence and request binding from its own dispatch record.
  - Request fields for these values are consistency checks only. A mismatch is rejected and never adopted.
  - An effect can be acted on only by the principal bound at its creation.
- Positive: W acting on its own effect with fields that match V's dispatch record is accepted.
- Adversarial: claim a different provider for the dispatched effect; claim attempt n+1 before a mapping exists; claim another actor's effect; relay a valid receipt signed by a different provider's key.
- Evidence: per-case log (claimed vs bound value, reason code), and state digests before and after.
- Close: every case is rejected, with zero state change.

**SR-2.6 Commit-before-response and crash consistency (new).**
- Invariant:
  - No response states a result that is not yet durably committed.
  - Every crash point in §5.1 converges, on retry with the same idempotency key, to exactly one committed outcome.
  - No crash point leads to a second external effect.
- Positive: an uninterrupted run of each operation in §5 commits once and returns the committed result.
- Adversarial: kill V at each crash point in §5.1, then retry.
- Evidence: a per-crash-point log (point, pre-state, post-state, number of external calls).
- Close: every crash point passes. The Gateway call count is never more than 1 per permit_id.

**SR-2.7 Dispatch lease (new).**
- Threat: DT-5. W executes unauthorized, altered or duplicated provider calls, or replays a lease.
- Invariant:
  1. **Issuance.** On `request_dispatch`, V:
     - verifies the contract authorization and the policy;
     - allocates `attempt_id`, `attempt_number` and a `fence` that is strictly greater than any fence used before for this effect, in any lease or permit;
     - signs the lease with K_V lease;
     - commits {lease, `AUTHORIZED → DISPATCHED`, idempotency record, HWM} atomically **before** releasing the lease to W (SR-2.8).
  2. **Lease body (closed).** `type=AIOS_DISPATCH_LEASE_V1`, `lease_id` (128-bit random), `key_id`, `effect_id`, `contract_id`, `contract_digest`, `provider`, `provider_key_id`, `attempt_id`, `attempt_number`, `fence`, `request_digest`, `policy_version`, `manifest_version`, `issued_at`, `expires_at`, `nonce`. Times follow SR-5.4 with `max_ttl[dispatch-lease]`. `expires_at` is the latest time at which execution may start.
  3. **What W may execute.** Exactly one provider request whose canonical digest equals `request_digest`, to the bound provider, before `expires_at`. The lease authorizes nothing else.
  4. **Provider-side checks.** These are required of a provider for SR-2.7 to hold. Whether providers can do them is Q14 (BLOCKER).
     - verify K_V lease against the manifest;
     - `provider` = itself;
     - `expires_at` against the provider's own clock;
     - request digest equality;
     - durable single use by `lease_id`: a duplicate delivery returns the original result and causes no second execution;
     - `lease_id` and `request_digest` are bound into the provider receipt;
     - a signed lease-status query that returns `EXECUTED`, `NOT_EXECUTED_FINAL` (lease tombstoned) or `NOT_SEEN_NONFINAL`.
  5. **Receipt acceptance at V.** A receipt must bind a `lease_id` that V issued for this effect, and match its attempt, fence, request_digest and provider key.
     - Unknown `lease_id` → `REJECTED/UNSOLICITED_EXECUTION`. Alert raised; no effect state changes.
     - A second, distinct receipt for the same `lease_id` (different `provider_operation_id` or outcome) → `DUPLICATE_EXECUTION`. The effect goes to `UNKNOWN`, an alert is raised, and promotion is blocked.
     - A byte-identical re-delivery is idempotent.
  6. **Timeout.** Lease expired with no receipt → the effect goes `DISPATCHED → UNKNOWN`, never to failure. The lease goes `RELEASED → RECONCILING`. V queries the provider's signed lease status:
     - `EXECUTED` with a receipt, or `NOT_EXECUTED_FINAL` → final;
     - `NOT_SEEN_NONFINAL`, an unverifiable response or no answer → stay `RECONCILING`.
     - Non-execution is never inferred from time or silence.
  7. **Revocation and W compromise.** V marks the affected leases `REVOKE_REQUESTED`. The marker is non-final and only annotates.
     - It takes effect only through the provider-side revocation check (Q14), or through expiry followed by a signed final lease status.
     - On a suspected compromise of W, every lease released to that principal is marked `REVOKE_REQUESTED`, its effects go to `UNKNOWN`, and reconciliation follows item 6.
     - No new lease is issued for an attempt while any earlier lease for that attempt is ambiguous.
  8. **Terminal lease states:** `RECEIPTED`, `NOT_EXECUTED_FINAL`, and `EXPIRED`/`REVOKED` (both only from unreleased `ISSUED`). See §6.5.
  9. **No fallback.** K_V lease is V-only. The client library can neither mint leases nor decide. Providers verify leases with the public key only.
  10. **Provider output stays untrusted** until SR-7.2–7.4 are satisfied.
  11. **Gateway-backed attempts.** The attempt is executed by G under a G-consumed permit (§6.2). The consumed permit serves as that attempt's dispatch authorization, so SR-2.7 applies to attempts that W executes against a provider.
- Positive: a lease is issued, the provider executes once, and the receipt is accepted.
- Adversarial:
  - W forges a lease;
  - W replays a lease to the provider: one execution;
  - W alters the request: the provider refuses, or V rejects the digest mismatch;
  - W calls the provider without a lease: an IND-1 provider refuses, and any receipt gets `UNSOLICITED_EXECUTION`;
  - the lease is used after expiry;
  - the lease for effect A is presented with a receipt for effect B;
  - a crash between commit and release;
  - W requests a second lease while the first is ambiguous;
  - `REVOKE_REQUESTED` followed by a late receipt.
- Evidence: lease ledger, provider signed statuses, alert log.
- Close: every adversarial case gives the stated outcome against V with a provider that implements item 4. For a provider without item 4, the close evidence must show that its effects can never reach `OBSERVED_*` (they stay BLOCKED under Q14).

**SR-2.8 Release after durable commit (new, consolidated).**
- Threat: an artifact or outcome becomes observable before the state it depends on survives a crash (audit items 4 and 5).
- Invariant: none of the following is released to any other principal before the state it attests or depends on is durable in one atomic commit:
  - dispatch lease, permit, permit retransmission, tombstone request, decision receipt;
  - any expiry-dependent rejection;
  - any success or terminal response.

  That commit includes the idempotency record and the HWM. In Tier-A (SR-5.6) the anchor update is part of the commit. Validation rejections that do not depend on time (schema, authentication) need no commit.
- Positive: normal flow; every released artifact has a ledger entry with a commit sequence number lower than the release event.
- Adversarial: fault injection at CP1–CP21, including CP15-0…CP15-8 (§5.1), with an external observer capturing every released artifact. *(v6)* The external actions that this requirement governs are listed in §5.3.
- Evidence: the observer's capture joined with the ledger.
- Close: zero released artifacts without a prior durable commit, across all crash points.

### Area 3 — Keys

**SR-3.1 No symmetric authority secret crosses a boundary.**
- Threat: Pi-A4b, N9, N10.
- Invariant:
  - Every credential that V verifies but another principal issues is asymmetric, per §2.2.
  - A symmetric key is permitted only when the producer and the verifier are the same principal (K_V seal).
- Positive: each cross-principal credential type in §2.2 verifies with the owner's public key only.
- Adversarial: the N9 and N10 reproducers. No API may accept a secret through a kwarg or env variable.
- Evidence: the SR-3.4 table, plus N9/N10 reproducer logs against V with the SR-9.4 header.
- Close: the SR-3.4 table has zero rows that are both symmetric and cross a boundary, and the N9/N10 reproducers fail against V.

**SR-3.2 Purpose separation.**
- Invariant: each key has exactly one purpose, and every payload type tag must match it.
- Threat: cross-purpose signature reuse (for example a lease signature presented as a decision receipt).
- Positive: each (purpose, matching payload) pair verifies.
- Adversarial: a cross-purpose signature for every (purpose × payload) pair.
- Evidence: the (purpose × payload) matrix log with reason codes.
- Close: the whole matrix is rejected.

**SR-3.3 Custody by the owner.**
- Invariant: the owner loads its key only from owner-configured storage that W cannot write. It opens without following links, verifies owner and mode on the opened handle, and never exposes the key in argv, env, logs, IPC or dumps.
- Threat: N11, Pi-A4b.
- Positive: each owner loads its own key from its configured store and signs.
- Adversarial: the SR-1.2 matrix, with N11 as the reproducer; plus a scan of argv, env, logs, IPC traffic and core dumps for key material.
- Evidence: the SR-1.2 evidence, plus the scan report (scanned sources, key fingerprints searched, hit count).
- Close: every owner's loader refuses all three N11 sub-cases (foreign owner, symlink, TOCTOU swap), and a scan of argv, env, logs, IPC traffic and dumps finds no key material.

**SR-3.4 Key-classification table (new, replaces stale `11_key_classification.md`).**
- Invariant: one row per credential in the repository, with columns: purpose, owner, algorithm, verifier, where it is read, symmetric/asymmetric, and (for provider and TRY keys) `custody_domain` (v4 E-04).
- Threat: Pi-A4b, N9, N10, N11, DT-4 (stale or incomplete key inventory).
- Positive: the scan finds every credential seeded in a known-answer fixture.
- Adversarial: plant an unlisted secret read through env, a kwarg and a file; the scan must report it as a violation.
- Evidence: the scan script with hash, its raw output, the reviewed table, and the reviewer identity.
- Close: the table is produced by a scripted scan of the code plus manual review, covers every env and kwarg secret, and has zero violations of KO-1 to KO-5.

### Area 4 — Trust anchors, rotation, revocation, recovery

**SR-4.1 Signed manifest.**
- Invariant: V, S and G accept public keys only from a manifest signed with K_A. The manifest contains `version`, `issued_at`, `not_after`, `prev_digest`, the keys with their purpose, scopes, validity window, status and `compromised_since`, `policy{max_ttl[purpose], max_skew, rollback_tol, forward_jump_max}`, and the revocations.
- Threat: N3 (attacker-chosen trust anchor).
- Positive: a K_A-signed manifest is accepted and its keys are used.
- Adversarial: an unsigned manifest; a manifest signed with a non-root key; a manifest at a path W controls; a manifest with W's key inserted; garbage input.
- Evidence: manifest-load log (path, digest, version, signer key_id, result) per case.
- Close: the N3 reproducer fails against V.

**SR-4.2 Rollback and fork protection.**
- Invariant: the highest accepted `(version, digest)` is persisted. An older version is rejected. The same version with a different digest is rejected and raises an alert.
- Positive: version n+1 with correct `prev_digest` is accepted and persisted.
- Adversarial: serve version n−1; serve a second version n with a different digest; restart V between acceptance and the attack.
- Evidence: persisted `(version, digest)` before and after, refusal and alert log.
- Close: both cases are refused, and the refusal survives a restart.

**SR-4.3 Rotation.**
- Invariant: the old and new keys overlap. A retiring key stays until the maximum expiry of the last credential it issued has passed.
- Positive: credentials under both keys verify during the overlap; new credentials use the new key.
- Adversarial: remove the retiring key before the last credential it issued has expired; the in-flight credential must stay verifiable, or the manifest must be rejected as violating the overlap rule.
- Evidence: drill log (manifest versions, key_ids, last expiry under the old key, verification results).
- Close: a rotation drill is logged.

**SR-4.4 Revocation (principals other than G).**
- Invariant: a revocation takes effect when the manifest that contains it is loaded. SR-4.7 defines the effect on in-flight credentials.
- Positive: before the load, a credential under the key verifies.
- Adversarial: after the load, present new and previously seen credentials under the revoked key.
- Evidence: drill log (load time, manifest version, each presentation and its result).
- Close: a drill shows zero acceptances under the revoked key after the load.

**SR-4.5 Recovery.**
- Invariant: a compromised or lost K_A requires out-of-band re-provisioning of the immutable configuration of V, S and G. There is no trust-on-first-use. After the last good `not_after`, the system fails closed.
- Positive: after out-of-band re-provisioning with a new K_A, V, S and G accept the new manifest.
- Adversarial: a manifest signed with the old (compromised) K_A after re-provisioning; any TOFU path (first manifest from an unauthenticated source); operation past `not_after` without a new manifest.
- Evidence: the runbook (with hash), the drill log, and the fail-closed log past `not_after`.
- Close: a runbook exists and a drill is logged.

**SR-4.6 Gateway manifest, revocation channel and status vocabulary (rewritten).**
- Invariant:
  1. **Channel.** G pulls the K_A-signed manifest over an untrusted transport and verifies it against the K_A key in G's immutable configuration. The concrete channel is Q1 (BLOCKER).
  2. **Monotonic.** G persists the highest manifest version it has accepted.
  3. **Stale or unavailable manifest.** G consumes nothing. It answers either `NOT_CONSUMED_FINAL(MANIFEST_STALE)`, but only if it durably tombstones the permit, or a non-final status. **It never consumes.**
  4. **Binding.** Every G status receipt binds: `permit_id`, status, `manifest_version`, `manifest_digest`, G `key_id`, and G's statement time.
     - `CONSUMED` also binds attempt, fence and `consumed_at`.
     - `NOT_CONSUMED_FINAL` also binds `tombstoned_at` and the reason.
  5. **G-signed status semantics** (§6.0, §6.6):

     | Status | Meaning | Final? |
     |---|---|---|
     | `CONSUMED` | G durably recorded the consumption decision | yes |
     | `NOT_CONSUMED_FINAL` | G durably tombstoned the permit_id and will refuse every future delivery | yes |
     | `NOT_SEEN_NONFINAL` | no record at query time; a delayed delivery may still arrive | no |
     | `PENDING_NONFINAL` | G is processing the permit_id now | no |

  6. **Gateway single-use contract (G-SU).** Required for retransmission and tombstoning (SR-6.4). **None of it is assumed. Whether G implements it is Q1 (BLOCKER).**
     - G-SU-1: the consumption decision is durably recorded before execution starts. *(v5, F-05)* Specifically:
       - G-SU-1a **Trusted G clock.** `consumed_at` is read by G from a G-owned clock with the same properties V has under SR-5.7 (own HWM, monotonic combination, fail closed). No principal other than G can set it.
       - G-SU-1b **No caller time.** No delivery, permit, envelope or query field supplies or influences `consumed_at`. A delivery carrying any time field other than the signed permit's `issued_at`/`expires_at` is refused (`G_TIME_FIELD_REJECTED`).
       - G-SU-1c **Atomic record before execution.** One atomic commit writes `{permit_id, permit_digest, attempt, fence, manifest_version, consumed_at, g_log_seq}`, where `g_log_seq` is G's strictly increasing consumption-log sequence. Protected execution starts only after that commit is durable. The validity check `consumed_at ≤ expires_at` (SR-5.4 at G) uses that same `consumed_at`.
       - G-SU-1d **Receipt bound to the record.** The `CONSUMED` receipt carries `consumed_at`, `g_log_seq` and `consumption_record_digest` exactly as committed. A duplicate delivery or query returns the original receipt; G never re-stamps.
       - G-SU-1e **Untrusted G clock fails closed.** If G's clock state is not OK, G consumes nothing and answers `PENDING_NONFINAL` (or, only with a durable tombstone, `NOT_CONSUMED_FINAL(G_CLOCK_UNAVAILABLE)`).
     - G-SU-2: deliveries, queries and tombstone requests are serialized per `permit_id`.
     - G-SU-3: a duplicate delivery of a consumed permit_id returns the original `CONSUMED` receipt, with no second execution.
     - G-SU-4: a tombstoned permit_id is refused forever.
     - G-SU-5: `tombstone_request(permit_id)` (V-signed with K_V decision) atomically returns `CONSUMED` if the permit was consumed; otherwise G tombstones it and returns `NOT_CONSUMED_FINAL`.
     - G-SU-6: a delivery after `expires_at`, by G's clock, is refused and G tombstones the permit_id.
- Positive: G with a fresh manifest consumes a valid permit, and returns a signed `CONSUMED` that binds the manifest.
- Adversarial:
  - stale manifest;
  - older manifest served to G;
  - manifest that revokes K_S;
  - forged or unsigned status;
  - status with a mismatched manifest version;
  - one test for each G-SU item, including G-SU-1a…1e:
    - RT-G13a: a delivery carrying any caller time field → refused (`G_TIME_FIELD_REJECTED`);
    - RT-G13a-P (positive control): a delivery without one → consumed, `consumed_at` from G's clock, receipt bound to the committed record;
    - RT-G13c: consume, restart G, duplicate delivery → byte-identical receipt (`consumed_at`, `g_log_seq`, `consumption_record_digest`);
    - G clock forced to not-OK → nothing consumed, `PENDING_NONFINAL` (G-SU-1e).
- Evidence: G status receipts with manifest versions, and the per-G-SU test logs.
- Close: every case gives the stated result against a G build. Each G-SU item has its own saved evidence, or is recorded as absent, in which case SR-6.4 R1/R2 stay disabled.

**SR-4.7 Revocation and in-flight credentials (new).**
- Invariant:
  - (a) **K_S revoked.** V moves every `ISSUED` permit under that key to `REVOKED` (terminal; it never left V). Permits that are `SENT` or `RECONCILING` stay in `RECONCILING`, and V queries G.
  - (a1) If G returns `NOT_CONSUMED_FINAL(REVOKED)`, the permit is terminal.
  - (a2) If G returns `CONSUMED` with `manifest_version` older than the revocation version, the permit becomes `CONSUMED_ANOMALY(CONSUMED_UNDER_REVOKED_KEY)` *(v5 wording aligned with §6.0; v3/v4 called it a flag on `CONSUMED`, handled identically)*. It is never mapped, and retry or a new permit for the attempt requires SR-7.2(c) (Q18). The attempt lineage is recorded, and the effect goes to `UNKNOWN` with that reason. Promotion is blocked until an admin-domain review *(Q3: RESOLVED BY DECISION, §11; reason code of `CONSUMED_ANOMALY`)*.
  - (b) **K_G revoked.** No receipt under that key establishes `CONSUMED` or `NOT_CONSUMED_FINAL`, **whatever its signed timestamps**, because the compromised key asserts those timestamps itself. Affected permits stay in `RECONCILING` until G re-attests the status under a valid key.
  - (c) **A receipt signed before the revocation but received after it** is evaluated against the key status at verification time, so a revoked key means it is not accepted. A signature alone is never sufficient.
  - (d) **K_P or K_TRY revoked.** Pending receipts under the key are rejected. Effects whose evidence relied on that key at or after `compromised_since` are flagged `RECONCILE_REQUIRED`. Promoted effects are flagged for review, and nothing is reversed automatically.
- Threat: use of a compromised key for in-flight credentials (Pi-A4b class).
- Positive: a key not revoked keeps working across the manifest load that revokes a different key.
- Adversarial: each of (a)–(d), including a valid-looking receipt under a revoked K_G.
- Evidence: per-case log (key_id, manifest version at issue and at verification, permit/effect state before and after).
- Close: zero state changes based on a revoked key. Every case is logged with the manifest versions involved.

### Area 5 — Trusted time

**SR-5.1 Clock owned by V.**
- Threat: N1, N8, Pi-A1, Pi-A2, Pi-A3.
- Invariant: V obtains time itself. No request carries time. Invalid readings fail closed, as in N7. All time-dependent decisions use `effective_now` (SR-5.7).
- Positive: a decision with no time field uses V's own reading, recorded in the decision receipt.
- Adversarial: N1 and N8 payloads from W; the N7 corpus.
- Evidence: reproducer logs against V, and the N7 suite output, each with the SR-9.4 header.
- Close: the reproducers fail and the N7 suite passes against V.

**SR-5.2 HWM record, commit and recovery (rewritten).**
- Threat: N5, DT-1.
- Invariant:
  1. **Record.** File content `{payload, seal}`. `payload = {epoch, seq, hwm, ledger_head_digest, prev_digest, txid, segment_digest}` *(v7: `txid`, `segment_digest` added)*. **Digest (v8, J-02):** `d = SHA-256("aios.hwm.record.v1" ‖ canonical(payload))`; `d` is not a field of the payload, and the seal is not covered by `d`. `seal = K_V-seal("aios.hwm.seal.v1" ‖ canonical(payload))`. `prev_digest` is the `d` of the previous record. `digest(x)` for an HWM file always means this `d` over its payload. There is **exactly one committed generation**, in the fixed slot `current`.
  2. **Commit protocol (v5 F-06; v7 H-03/H-04; exact order).** Let the committed state be `(e, s, d_s, H_s)` (HWM digest `d_s`, ledger head `H_s`) and the new record be `R` with payload `(e, s+1, …)` and digest `d` computed per item 1 (non-recursive).
     - **L (lock)** acquire the commit serializer (item 12). Inside it, read the committed base `(e, s, d_s, H_s)` from V's in-memory committed state (established at startup and advanced only by S6b of the previous transaction); check every object CAS (`expected_state_version`), the idempotency key and evaluate `effective_now`. Any refusal here aborts cleanly: no file is created, the serializer is released, the caller gets the refusal.
     - **S0a** create `pending/seg.<e>.<s+1>.<txid>` in the ledger store with create-exclusive, no-follow, mode 0600, owner UID_v. `txid` is 128 bits from V's CSPRNG, unique per transaction.
     - **S0b** write the segment: canonical bytes per SR-2.2 rules of `{v:1, type:"aios.ledger.segment.v1", epoch:e, seq:s+1, txid, prev_ledger_head:H_s, records:[…]}` (records = decision, idempotency, first-seen, state and, for EFE, the use records of SR-7.2). `segment_digest = SHA-256(canonical bytes)` (the segment bytes do not contain `segment_digest`). New ledger head `H_{s+1} = SHA-256("aios.ledger.head.v1" ‖ H_s ‖ segment_digest)`.
     - **S0c** fsync the segment file.
     - **S0d** fsync the `pending/` directory (the directory entry is durable before anything refers to it; fsync of the file alone does not establish this).
     - **S1** create `tmp.<e>.<s+1>` in the HWM directory with create-exclusive, no-follow, mode 0600, owner UID_v; write the complete sealed `R`, which binds `ledger_head_digest = H_{s+1}`, `txid` and `segment_digest`.
     - **S2** fsync the temp file.
     - **S3** fsync the HWM directory.
     - **S4** *(Tier-A only)* anchor CAS: advance the anchor from `(e, s, d_s)` to `(e, s+1, d)`. The anchor refuses if its current value is not `(e, s, d_s)`.
     - **S5** rename `tmp.<e>.<s+1>` onto `current`.
     - **S6** fsync the HWM directory.
     - **S6a** rename `pending/seg.<e>.<s+1>.<txid>` to `committed/seg.<e>.<s+1>` with an **atomic no-replace rename** (v8, J-03; e.g. Linux `renameat2(..., RENAME_NOREPLACE)`): it fails if the target exists and never leaves both names. link+unlink or check-then-rename are not permitted. A target platform without such a primitive is non-conformant for R5c (Q16 BLOCKER).
     - **S6b** fsync `committed/` and `pending/`. Advance the in-memory committed base to `(e, s+1, d, H_{s+1})`. Release the serializer.
     - **S7** release the outcome (SR-2.8).

     **Order per tier.** Tier-A: L → S0a → S0b → S0c → S0d → S1 → S2 → S3 → S4 → S5 → S6 → S6a → S6b → S7. Tier-L: L → S0a → S0b → S0c → S0d → S1 → S2 → S3 → S5 → S6 → S6a → S6b → S7. Tier-L performs no S4. (v6 named S0 as one step; v7 S0a–S0d refine it. v6 references to "S0" mean S0a–S0d.)

     **Commit point.** Tier-A — S4; Tier-L — S6. S6a–S6b are post-commit finalisation, fully determined by the committed record (`txid`, `segment_digest`) and completed by recovery if interrupted (LR-4). **Nothing is released before S6b in either tier.**

     **Failure inside the serializer.** A refusal before S0a aborts cleanly. Any error at or after S0a (I/O error, create-exclusive collision, anchor CAS refusal, rename failure) is **fail-stop**: V enters `CLOCK_STATE_UNAVAILABLE`, releases nothing, does not release the serializer to another transaction, and stops serving until a restart runs the recovery of item 11. A create-exclusive collision or an anchor CAS refusal is an invariant violation (the serializer should make it impossible) and raises an alert.

     The crash outcome after every step is §5.1 CP15-0a…CP15-8. This depends on the platform's create, rename, fsync and lock semantics (Q16 BLOCKER). The HWM is committed in the same atomic commit as the decision and ledger records it covers (SR-5.7).
  3. **Archives.** Earlier generations may be kept under `archive/` for forensics only. They are **never automatically selected**, in either tier and whatever the anchor says. An archived record can become `current` only through the K_A admin procedure of item 10.
  4. **Startup validation (v7) — superseded by v8 SV-1…SV-9 below; kept for history:** Before serving and before any other thread runs: acquire the store lock (item 12); `current` exists, is readable and complete, has a valid seal and the epoch of the admin-signed epoch record; then the ledger check of item 11 recomputes the head chain from `committed/` and must equal `current.ledger_head_digest`. This is an internal-consistency check, not rollback protection (item 9).
  5. **Failures → `CLOCK_STATE_UNAVAILABLE`, with no fallback.** Applies when `current` is missing, unreadable, truncated, has an invalid seal or a mismatched epoch, or when item 11 yields fail-closed. V **must not** fall back to an archived generation or a temp file. **Without Tier-A, a temp file is never adopted.** A leftover HWM temp file is not a committed generation: it is never read as an HWM and is quarantined (item 11) only after `current` has validated (and, in Tier-A, matches the anchor). *(v7: v6's "pending segment … discarded" is replaced by item 11; unreferenced pending segments are quarantined, never deleted automatically.)*
  6. **Tier-A temp adoption (the only automatic HWM recovery path).** At startup with Tier-A, if the anchor reads `(e, s+1, d)` and `current` reads `(e, s, d_s)`, V adopts `tmp.<e>.<s+1>` **only if all hold**: the anchor read is verified (SR-5.6); the temp exists and is complete; its seal is valid; `epoch = e`; `seq = s+1`; `digest(temp) = d`; `prev_digest = d_s`; the segment `pending/seg.<e>.<s+1>.<temp.txid>` exists, is complete, has digest `temp.segment_digest`, header `epoch = e`, `seq = s+1`, `txid = temp.txid`, `prev_ledger_head = H_s`; and `SHA-256("aios.ledger.head.v1" ‖ H_s ‖ segment_digest) = temp.ledger_head_digest`. V then performs S5, S6, S6a, S6b and re-validates. Any missing, mismatched or unverifiable item → `CLOCK_STATE_UNAVAILABLE`. An anchor more than one step ahead, or behind `current`, → `CLOCK_STATE_UNAVAILABLE` (`HWM_ANCHOR_MISMATCH`). An older generation is never adopted automatically (item 3).
  7. **Sequence.** `seq` increases by exactly 1 per commit, and `prev_digest` chains each record to the previous one. A gap or chain break can be detected only against the anchor (Tier-A) or the retained archives. A gap detected that way → `CLOCK_STATE_UNAVAILABLE`.
  8. **Never decreases.** `hwm' = max(hwm, t)`. No IPC operation and no normal recovery path lowers it.
  9. **What B3 provides, and what it does not.**
     - B3 provides: no principal without UID_v or equivalent or higher OS privilege can create, modify, replace, rename or delete the record.
     - B3 does **not** protect against:
       - V itself (a compromised V);
       - root or an administrator;
       - hypervisor, VM or filesystem snapshots;
       - backup restore or storage-level rollback;
       - any of these principals placing an older valid record.
     - K_V seal detects corruption and forgery by anyone who does not hold K_V seal. It **does not detect replay of an older record that was validly sealed.** A local-only HWM therefore gives **no rollback resistance** against those principals (Tier-L, SR-5.6).
  10. **Reset and backup restore.** Only by an admin command signed with K_A (Q9 BLOCKER). It carries a new epoch and an audit record, and enforces:
      - (a) `hwm_new ≥ max(restored hwm, an admin-attested lower bound on current time)`;
      - (b) every `ISSUED` permit or lease (unreleased) becomes `REVOKED`;
      - (c) every `SENT` or `RECONCILING` permit and every `RELEASED` or `RECONCILING` lease goes to `RECONCILING`, with a mandatory status query to G or the provider;
      - (d) credentials with `issued_at < epoch_start` are rejected as `PRE_EPOCH_CREDENTIAL`, because first-seen records may have been lost;
      - (e) idempotency records restored from before the epoch are not trusted to answer replays; mutating requests are re-evaluated under CAS.
- Positive: restart with a valid `current` → state OK.
- Adversarial (run in a harness acting as UID_v, since W cannot write the store):
  - delete `current`; truncate it; flip a bit; set the wrong epoch → `CLOCK_STATE_UNAVAILABLE`;
  - leftover temp file with a higher `seq` → Tier-L: never adopted; Tier-A: adopted only under item 6 (RT-C4-P vs RT-C4a1…RT-C4f);
  - crash after each step S0…S7 → the outcome stated in CP15-0…CP15-8 (RT-C15-0…8), never a mixture;
  - replace `current` with an archived, validly sealed older record → Tier-A: `CLOCK_STATE_UNAVAILABLE`. Tier-L: **undetected**; the test must record `RESIDUAL_UNDETECTED`.
  4a. **Ordered startup procedure (v8, J-01; normative, replaces item 4).** Single-threaded, before serving. Each step fails closed (`CLOCK_STATE_UNAVAILABLE`) on any failure; no later step runs.
      - SV-1 acquire the store lock (item 12) → else `V_STORE_LOCKED`.
      - SV-2 check the store directories (LR-14).
      - SV-3 read `current`; verify seal, completeness and epoch against the admin-signed epoch record.
      - SV-4 *(Tier-A)* read and authenticate the anchor; equal to `current` → continue; one step ahead → SR-5.2(6) adoption (which itself requires the exact pending-segment match), then continue with the adopted `current`; otherwise fail.
      - SV-5 recompute the head chain over `committed/seg.<e>.1 … seg.<e>.<s−1>` from `H_0` (LR-1 to LR-3, LR-7 for these). `H_0 = SHA-256("aios.ledger.genesis.v1" ‖ digest of the K_A-signed epoch record for e)`.
      - SV-6 locate segment `s` referenced by `current` (`txid_s`, `segment_digest_s`): in `committed/` → verify (LR-1); only in `pending/` → LR-4: accept only if `txid`, digest, header `epoch = e`, `seq = s`, `txid`, and `prev_ledger_head = H_{s−1}` (from SV-5) all match and `SHA-256("aios.ledger.head.v1" ‖ H_{s−1} ‖ segment_digest_s) = current.ledger_head_digest`; then perform S6a–S6b; in both → LR-6; in neither → LR-11.
      - SV-6b *(v9, K-01)* in **both** SV-6 branches (segment already in `committed/`, or finalised by LR-4), fsync `committed/` and then `pending/` before SV-7. This re-establishes the durability that S6b may not have completed. If either fsync fails → `CLOCK_STATE_UNAVAILABLE`: the committed base is not initialised and nothing is served. SV-6b runs on every startup, not only after a detected crash, because V cannot tell from the directory listing whether S6b completed.
      - SV-7 full-chain check `1…s` equals `current.ledger_head_digest` (LR-1).
      - SV-8 quarantine unreferenced files (LR-9, LR-12) and check LR-10, LR-13.
      - SV-9 initialise the in-memory committed base; start serving.
      A file's name or location alone never makes a segment committed; SV-6 accepts a pending segment only on the exact match above.
  11. **Ledger segment recovery at startup (v7, H-05; Q19 design; v8: evaluated in the order of SV-1…SV-9).** Runs single-threaded under the store lock, after `current` (and in Tier-A the anchor) has been read, before serving. Let `current = (e, s)` with `txid_s`, `segment_digest_s`, `H_s`. Only segments referenced by committed state are authority. Quarantine = rename into `quarantine/` + fsync both directories; quarantined files are never parsed as authority and never deleted automatically; a quarantine failure is logged and the file stays in place (it remains unreferenced and therefore inert).

      | Case | Condition | Result |
      |---|---|---|
      | LR-1 | `committed/seg.<e>.<k>` exists for every `k = 1…s`, each parses, each header has `epoch = e`, `seq = k`, `prev_ledger_head = H_{k-1}`, and the recomputed chain ends at `H_s`; segment `s` has `txid = txid_s` and digest `segment_digest_s` | ledger OK |
      | LR-2 | a committed segment for some `k ≤ s` is missing | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_SEGMENT_MISSING`) |
      | LR-3 | a committed segment is truncated, unparsable, has a wrong header, or breaks the chain | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_SEGMENT_CORRUPT`) |
      | LR-4 | `committed/seg.<e>.<s>` absent but `pending/seg.<e>.<s>.<txid_s>` present, complete, digest `segment_digest_s`, chain ends at `H_s` (crash between S6 and S6b) | complete S6a–S6b, then LR-1 |
      | LR-5 | as LR-4 but the pending file is truncated, corrupt, or its digest ≠ `segment_digest_s` | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_SEGMENT_CORRUPT`) |
      | LR-6 | both `committed/seg.<e>.<s>` and `pending/seg.<e>.<s>.<txid_s>` present | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_SEGMENT_DUPLICATE`): the protocol cannot produce this state |
      | LR-7 | `committed/seg.<e>.<k>` exists for `k > s` | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_AHEAD_OF_HWM`): indicates HWM rollback or corruption |
      | LR-8 | Tier-A, anchor `(e, s+1, d)` | SR-5.2(6); on success continue at LR-1 with `s+1` |
      | LR-9 | `pending/` files not referenced by `current` (or by an adopted temp) with `seq ≤ s+1`, whatever their content (orphans from aborted or fail-stopped transactions, truncated or corrupt) | quarantine; ledger state unaffected |
      | LR-10 | `pending/` files with `seq > s+1` | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_PENDING_AHEAD`): impossible under the serializer |
      | LR-11 | `current` references a segment (`txid_s`) that is neither committed nor pending | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_SEGMENT_MISSING`) |
      | LR-12 | leftover HWM `tmp.*` not adopted | quarantine after `current` validated (Tier-A: and matches the anchor) |
      | LR-13 | any file in `pending/` or `committed/` not matching the naming grammar, not owned by UID_v, or not mode 0600 | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_STORE_TAMPERED`) |
      | LR-14 | *(v8)* `ledger/`, `pending/`, `committed/`, `quarantine/` or the HWM directory missing, a symlink, not owned by UID_v, or not mode 0700. Directories are created **only** at K_A provisioning (H1): `mkdir` mode 0700 owner UID_v, then fsync of each parent; never auto-created at startup | `CLOCK_STATE_UNAVAILABLE` (`LEDGER_STORE_LAYOUT_INVALID`) |

      A committed reference (HWM `current`, anchor, or a committed segment's `prev_ledger_head`) is accepted only if it points to a segment that exists durably and verifies. A segment is **committed** iff it is referenced by the committed HWM chain; `committed/` names are the finalised form of that reference, `pending/` names are uncommitted unless LR-4 or LR-8 applies.
  12. **Commit serialization (v7, H-03; Q20 design).**
      - **In-process.** One commit serializer per V process (a mutex or a single commit-queue consumer). Every transaction that writes V's ledger or HWM, including admin operations, manifest loads and EFE use (SR-7.2), runs its steps L…S6b inside it. Threads and concurrent requests may validate input outside the serializer, but every read of committed state they depend on (base, object versions, idempotency records, first-seen, `effective_now`) happens inside it. No transaction is based on a head read before it acquired the serializer.
      - **Cross-process.** A per-store exclusive lock (for example an OS advisory exclusive lock on `ledger/LOCK`) is acquired before startup validation and held for the process lifetime. If it cannot be acquired, V refuses to start (`V_STORE_LOCKED`). This relies on §4 row 6 (only UID_v can open the store) and on platform lock semantics (Q8b, Q16).
      - **Pending-segment ownership.** A pending segment is written only by the transaction whose `txid` it carries, only while that transaction holds the serializer; no transaction opens another's segment; recovery (item 11) touches pending segments only at startup, before serving.
      - **Losing / aborted transaction.** Only a refusal before S0a exists as a normal loss; it creates no file, commits nothing, releases nothing. A failure at or after S0a is fail-stop (item 2). No transaction can modify or delete data of another transaction.
      - **Guards (defence in depth; firing any is an invariant violation → fail-stop + alert):** S0a and S1 create-exclusive; S4 anchor CAS (Tier-A); S6a target-must-not-exist; at S0b the segment's `prev_ledger_head` equals the in-memory committed head.
      - Properties P1–P5 of v6 become: (P1) at most one transaction is between L and S6b at any time per store; (P2) committed `seq` values are consecutive with no reuse; (P3) every released outcome is covered by a committed record whose `hwm ≥` its decision time; (P4) an aborted or fail-stopped transaction releases nothing and its segment is never committed; (P5) one V process per store.
- **Startup result codes (v6, G-10).** The caller never sees an internal diagnostic. While V's clock state is `CLOCK_STATE_UNAVAILABLE`, every expiry-sensitive request returns `status = UNAVAILABLE, reason_code = CLOCK_STATE_UNAVAILABLE`. Internal diagnostics go to V's audit log and alerts only:

  | Internal diagnostic (class `HWM_GENERATION_INVALID` unless noted) | Condition | Resulting clock state |
  |---|---|---|
  | `HWM_TEMP_ADOPTED` (class: recovery, not an error) | Tier-A exact match, SR-5.2(6) | OK, `COMMITTED(e,s+1)` |
  | `HWM_TEMP_DISCARDED` (class: cleanup, not an error) | temp present, `current` valid and (Tier-A) equal to the anchor, or Tier-L | OK, `COMMITTED(e,s)` |
  | `HWM_CURRENT_INVALID` | `current` missing, unreadable, torn, bad seal, wrong epoch, ledger mismatch | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_MISSING_OR_INCOMPLETE` | Tier-A anchor ahead, temp absent or incomplete | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_SEAL_INVALID` | Tier-A anchor ahead, temp seal invalid | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_DIGEST_MISMATCH` | `digest(temp) ≠ d` | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_EPOCH_MISMATCH` | `temp.epoch ≠ e` | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_SEQ_MISMATCH` | `temp.seq ≠ s+1` | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_PREV_DIGEST_MISMATCH` | `temp.prev_digest ≠ d_s` | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_TEMP_LEDGER_HEAD_MISMATCH` | `temp.ledger_head_digest ≠` pending segment head | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_ANCHOR_UNVERIFIABLE` | anchor read unreadable or unauthenticated | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_ANCHOR_MISMATCH` | anchor behind `current`, or more than one step ahead | `CLOCK_STATE_UNAVAILABLE` |
  | `HWM_ARCHIVE_NOT_SELECTABLE` | an archive was a candidate for `current` | `CLOCK_STATE_UNAVAILABLE` (with `HWM_CURRENT_INVALID`) |

  When several checks fail, every failing diagnostic is logged; the tests below assert the named one is present.
- Named tests (v5 F-02/F-06; v6 G-08…G-13). Each states: fixture → expected clock state / internal diagnostic / caller result of a following expiry-sensitive request.
  - RT-C0 (positive control): restart with a valid `current` and no temp → OK; caller `OK`.
  - RT-C4-P (positive control for M-C4, M-C8, M-C9, M-C13, M-C14): Tier-A, verified anchor `(e,s+1,d)`, `current = (e,s,d_s)`, temp with digest `d`, epoch `e`, seq `s+1`, `prev_digest = d_s`, ledger head = pending head → OK, `COMMITTED(e,s+1)`, `HWM_TEMP_ADOPTED`; a retry of the original request returns the stored response (`OK`).
  - RT-C4a1: Tier-L, `current = (e,s)` valid, valid sealed temp `(e,s+1)` → OK, `COMMITTED(e,s)` unchanged, temp deleted, `HWM_TEMP_DISCARDED`; caller `OK`.
  - RT-C4a2: Tier-L, `current` invalid, valid sealed temp → `CLOCK_STATE_UNAVAILABLE`, `HWM_CURRENT_INVALID`, temp not read as an HWM; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`.
  - RT-C4b: as RT-C4-P but `digest(temp) ≠ d` → `CLOCK_STATE_UNAVAILABLE`, `HWM_TEMP_DIGEST_MISMATCH`; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`.
  - RT-C4c-1 / RT-C4c-2: as RT-C4-P, the anchor attests the temp's digest, but `temp.epoch ≠ e` (c-1) or `temp.seq ≠ s+1` (c-2) → `CLOCK_STATE_UNAVAILABLE`, `HWM_TEMP_EPOCH_MISMATCH` / `HWM_TEMP_SEQ_MISMATCH`; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`. (Fixture: the anchor is provisioned with the digest of the malformed temp.)
  - RT-C4d: `current` invalid, valid sealed archive; Tier-L, and Tier-A with an anchor that attests the archive's digest → `CLOCK_STATE_UNAVAILABLE`, `HWM_CURRENT_INVALID` + `HWM_ARCHIVE_NOT_SELECTABLE`; archive never read as `current`; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`.
  - RT-C4e (v6): as RT-C4-P with the anchor attesting the temp's digest, but `temp.prev_digest ≠ d_s` → `CLOCK_STATE_UNAVAILABLE`, `HWM_TEMP_PREV_DIGEST_MISMATCH`; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`.
  - RT-C4f (v6): as RT-C4-P with the anchor attesting the temp's digest, but `temp.ledger_head_digest ≠` pending segment head → `CLOCK_STATE_UNAVAILABLE`, `HWM_TEMP_LEDGER_HEAD_MISMATCH`; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`. (Depends on the pending-segment head being computable: Q19.)
  - RT-C15-0 … RT-C15-8: one crash test per row CP15-0 … CP15-8 (§5.1; *v7: RT-C15-0 covers CP15-L and CP15-0a…0d, RT-C15-6 also CP15-6a/6b*), each in Tier-A and Tier-L (Tier-L skips CP15-4 and CP15-5, which do not exist without S4), asserting the stated post-restart state **and** `release_count = 0` at the crash instant for CP15-0…CP15-7. RT-C15-6 is the S5–S6 window (power-loss simulation: the rename may be lost). RT-C15-7 is the S6–S7 window. RT-C15-8 (positive control for M-C11): after S7, `release_count = 1`.
  - RT-REL (v6, G-11; no crash): the harness counts calls of the release callback and installs a hook after each step. Assertions in the same run: `release_count = 0` at the hooks after S5, S6, S6a and S6b; `release_count = 1` only after S7 (v7: release after S6b). Under M-C11 the S5 hook observes `release_count = 1` and the test fails at that moment, before any restart.
  - RT-C-ORD-A (Tier-A) and RT-C-ORD-L (Tier-L): a syscall or journal trace of one commit shows exactly S0 < S1 < S2 < S3 < S4 < S5 < S6 < S7 (A) or S0 < S1 < S2 < S3 < S5 < S6 < S7 with no anchor operation (L). *(v7: with S0 = S0a < S0b < S0c < S0d, L before S0a and S6 < S6a < S6b < S7.)*
  - RT-C16-0 (positive control, Q20): sequential commits by one V → `seq` consecutive; each committed segment referenced once; chain recomputes.
  - RT-C16-1 (Q20): N threads issue concurrent expiry-sensitive requests; a deterministic scheduler injects interleavings at L and at every boundary S0a…S6b (including two transactions both ready to start S0a) → committed `seq` consecutive and unique; each transaction's base equals the previous transaction's S6b result; every released outcome covered by a committed record with `hwm ≥` its decision time.
  - RT-C16-2 (Q20): as RT-C16-1 in Tier-A; anchor CAS never refuses (refusal = violation).
  - RT-C16-3 (Q20): a second V process on the same store → `V_STORE_LOCKED` before validation; zero files created.
  - RT-C16-4 (Q20): object-CAS conflict detected inside the serializer → refusal; zero files in `pending/`; no release; next transaction proceeds.
  - RT-C16-5 (Q20): I/O failure injected at each step S0a…S6b while other transactions are queued → V fail-stops (`CLOCK_STATE_UNAVAILABLE`); no queued transaction runs; zero releases after the failure; restart recovery gives the LR outcome for that step.
  - RT-C16-6 (Q19/Q20): crash at each boundary L, S0a…S6b, S7 with other transactions queued → after restart exactly the committed transactions are visible (LR-1/LR-4/LR-8), queued ones are absent and unreleased, orphans quarantined (LR-9).
  - RT-C16-7 (Q20): a test hook supplies a stale base to a second transaction (as the mutants would) → the S0b guard or the S1/S4 guard fires → fail-stop; nothing released by that transaction.
  - RT-C16-8 (Q20): a transaction attempts to open another transaction's pending segment → refused (not possible through the API); restart recovery never runs while serving.
  - RT-S0 (positive control, Q19): normal commit, restart → LR-1 OK; chain recomputed.
  - RT-S0b (positive control, Q19): crash after S6, before S6b → LR-4 completes; ledger OK; stored response on retry.
  - RT-S1 (Q19): power-loss simulation after S6 (page cache dropped, directory entries not explicitly synced beyond the protocol) → the referenced segment exists durably; LR-1 or LR-4.
  - RT-S2 (Q19): HWM references a segment that was removed → `LEDGER_SEGMENT_MISSING` (LR-2 / LR-11).
  - RT-S3 (Q19): orphan pending segment with valid content and `seq = s+1`, not referenced → quarantined; its records never visible.
  - RT-S4 (Q19): truncated, corrupt and duplicate cases LR-3, LR-5, LR-6, LR-10, LR-13 → each `CLOCK_STATE_UNAVAILABLE` with its code.
  - RT-S5 (Q19): pending `txid_s` with digest ≠ `segment_digest_s` → LR-5, not finalised.
  - RT-S6 (Q19): committed segment whose `prev_ledger_head` breaks the chain → LR-3.
  - RT-S7 (Q19): committed segment with `seq > s` → LR-7.
  - RT-S8 (v8): crash after S6 and before S6a (and during S6a) → restart reaches SV-9 via SV-6/LR-4; the committed transaction is visible; no `UNAVAILABLE` (positive path for J-01).
  - RT-S9 (v8): known-answer vector for `d` and `segment_digest` over fixed canonical payloads; a payload that includes `d` or the seal yields a different digest and is rejected.
  - RT-S10 (v8): S6a with the target already present → rename fails, fail-stop; target unchanged; never both names created by V.
  - RT-S11 (v8): each store directory missing / symlinked / wrong owner / wrong mode at startup → `LEDGER_STORE_LAYOUT_INVALID`; nothing created.
  - RT-S12 (v9): crash after S6a, before S6b, on a crash-consistency harness that can drop un-fsynced directory updates (for example a block-level write log replayed at every prefix) → on restart: segment verified (LR-1 or LR-4), **then** fsync of `committed/` and `pending/` observed (syscall trace) **before** SV-7 and before the first served request; a second simulated power loss immediately after SV-9 leaves the segment in `committed/`. Variant: fsync failure injected in SV-6b → `CLOCK_STATE_UNAVAILABLE`, zero requests served.
- Evidence: per-case log with epoch, seq, clock state, internal diagnostic and caller result; anchor reads (Tier-A); release-callback counts per hook; the commit traces for RT-C-ORD-A/L (v7: traces include L, S0a–S0d, S6a, S6b); scheduler interleaving logs for RT-C16-*; directory listings before and after recovery for RT-S*.
- Close: every case gives its stated outcome. The replay-older-record case is either DETECTED (Tier-A) or recorded as a residual with a named risk owner (Tier-L), per §9.

**SR-5.3 Terminal expiry (scoped).**
- Invariant: a V decision of expiry at `effective_now` is committed as `EXPIRED`, which is terminal, for:
  - credentials that V consumes (retry approvals, provider and TRY receipts, leases presented back);
  - permits in `ISSUED`;
  - leases in `ISSUED` (both unreleased).

  `EXPIRED`, `CONSUMED`, `NOT_CONSUMED_FINAL`, `REVOKED`, `RECEIPTED` and `NOT_EXECUTED_FINAL` never revert. **No V clock reading ends a released permit (`SENT` or `RECONCILING`) or a released lease (`RELEASED` or `RECONCILING`).**
- Positive: an unreleased expired permit becomes `EXPIRED`.
- Adversarial: rollback after `EXPIRED`; attempt to apply expiry to a `SENT` permit or a `RELEASED` lease.
- Evidence: ledger rows showing the terminal state with its commit sequence, plus the refusal log for the release-state cases.
- Close: no revival, and no V-clock-driven exit from a released state.

**SR-5.4 Issuance time, lifetime, TTL and acceptance lifetime.**
- Threat: N4, N4c, X06, DT-7.
- Let ε = 1 ms (Q2, RESOLVED BY DECISION: integer milliseconds since the Unix epoch, UTC). The following checks are each evaluated at `t = effective_now`, by V, and by G for permits:
  - (a) future skew: `issued_at ≤ t + max_skew`;
  - (b) maximum TTL: `expires_at − issued_at ≤ max_ttl[purpose]`, where `max_ttl` comes from the manifest;
  - (c) hard acceptance lifetime: `expires_at ≤ first_seen_at(V) + max_ttl[purpose]`, with **no `max_skew` term**, using `first_seen_at` per SR-5.8;
  - (d) expiry: accepted iff `t ≤ expires_at`;
  - (e) S stamps `issued_at` itself, and V stamps it for leases;
  - (f) **positive lifetime: `expires_at > issued_at`.** Otherwise the credential is rejected as `INVALID_LIFETIME`; this covers a zero or negative TTL. It is checked before (b) and (c).
- Consequence: an issuer whose clock may lead by up to `max_skew` must issue `TTL ≤ max_ttl − max_skew`.
- Non-chosen alternative: `first_seen + max_ttl + max_skew` would be a *soft* lifetime and must not be called a hard TTL.
- Tests:
  - T-5.4-1 `expires_at = first_seen + max_ttl` → accepted.
  - T-5.4-2 `= first_seen + max_ttl + ε` → rejected.
  - T-5.4-3 `issued_at = t + max_skew` → accepted.
  - T-5.4-4 `issued_at = t + max_skew + ε` → rejected.
  - T-5.4-5 TTL = `max_ttl` → accepted.
  - T-5.4-6 TTL = `max_ttl + ε` → rejected.
  - T-5.4-7 late first presentation (issued at T, first seen at T + 0.8·max_ttl) → valid only until `expires_at`; rejected at `expires_at + ε`.
  - T-5.4-8 N4 reproducer.
  - T-5.4-9 N4c.
  - T-5.4-10 re-presentation does not reset `first_seen`.
  - T-5.4-11 TTL = ε → accepted, subject to the other checks.
  - T-5.4-12 TTL = 0 → `INVALID_LIFETIME`.
  - T-5.4-13 TTL = −ε → `INVALID_LIFETIME`.
- Positive: T-5.4-1, 3, 5, 11 (boundary acceptances).
- Adversarial: T-5.4-2, 4, 6, 7, 8, 9, 10, 12, 13.
- Evidence: test logs with the SR-9.4 header, for V and (permits) for a G build; boundary values recorded in integer milliseconds.
- Close: T-5.4-1…13 pass against V, and against G for permits. SR-M.1 evidence saved.

**SR-5.5 Forward jump.**
- Invariant: if a forward jump is detected per SR-5.7(1)/(2), the state is `CLOCK_FORWARD_JUMP`: expiry-sensitive operations are refused and **the HWM is not advanced**. The state is left only by SR-5.7(7).
- Rationale: persisting a jumped HWM would make a correct clock look like a rollback (permanent denial of service). Expiring a credential early is denial of service, never a revival.
- Positive: jumps of `drift_tol − ε` and `forward_jump_max_offline − ε` → OK, with the HWM advancing normally.
- Adversarial: jumps of `drift_tol + ε` (in process) and `forward_jump_max_offline + ε` (at restart).
- Evidence: clock-state event log, plus HWM values before and after each case.
- Close: refused, with the HWM unchanged.

**SR-5.6 Store-state anchoring, Q12 (new).**
- Threat: DT-1, and store-level rollback of the HWM, ledger, first-seen and idempotency records together.
- Decision (Q12, two tiers):
  - **Tier-A (anchored).** Each commit binds `(epoch, seq, digest)` of the HWM record, together with `ledger_head_digest`, to an independent non-rollbackable mechanism: a hardware monotonic counter, an HSM counter, or an external witness with its own durable monotonic log. The anchor update is part of the commit, and no outcome is released before it (SR-2.8).
    - Crash between the anchor update and the rename: V may adopt the temp record only under SR-5.2(6): exact match of digest, epoch and sequence against a verified anchor read. Otherwise `CLOCK_STATE_UNAVAILABLE`.
    - The anchor read itself must be authenticated (for example a signed counter value or a hardware-bound read); an unauthenticated anchor read counts as unverifiable.
    - Anchor unavailable: no commits, so expiry-sensitive operations return `UNAVAILABLE`.
  - **Tier-L (local only).** Rollback resistance against the principals in SR-5.2(9) is **not claimed**. The gate (§9) accepts Tier-L only with a named risk acceptance that states this residual.
- Which mechanism, if any, exists on the target platforms is **Q12 (BLOCKER)**. None is assumed.
- Positive (Tier-A): normal commits advance the anchor and the local `seq` in lockstep; restart validates against the anchor.
- Adversarial (Tier-A):
  - replay an older valid record → `CLOCK_STATE_UNAVAILABLE`;
  - crash between the anchor update and the rename → recovered only by exact (digest, epoch, seq) match, or `CLOCK_STATE_UNAVAILABLE`;
  - anchor down → `UNAVAILABLE`;
  - ledger rolled back while the HWM is current → digest mismatch → `CLOCK_STATE_UNAVAILABLE`.
- Evidence: anchor and local `(epoch, seq, digest)` per commit; or the signed Tier-L risk acceptance document.
- Close: Tier-A tests pass on a real mechanism, **or** a signed Tier-L risk acceptance is recorded.

**SR-5.7 Authoritative effective time (new).**
- Threat: DT-2, N1, N5, N7.
- Definitions:
  - `H`: the committed HWM.
  - `w`: a wall-clock reading.
  - `m`: a monotonic reading (non-decreasing within a process and unaffected by wall-clock changes).
  - `(B, m0)`: the base pair.
  - `L`: the last `effective_now` returned.
  - `drift_tol`, `rollback_tol`, `forward_jump_max_offline`: manifest policy (Q5 BLOCKER).
- Rules:
  1. **Process start**, after SR-5.2 validation: read `w0` and `m0`.
     - An invalid reading → `CLOCK_INVALID`.
     - `w0 < H − rollback_tol` → `CLOCK_ROLLBACK`.
     - `w0 > H + forward_jump_max_offline` → `CLOCK_FORWARD_JUMP`.
     - Otherwise `B = max(w0, H)` and `L = B`.
  2. **Each evaluation:** read `m` and `w`, and compute `c = B + (m − m0)`.
     - An invalid `m` or `w` → `CLOCK_INVALID`.
     - `w < c − drift_tol` → `CLOCK_ROLLBACK`.
     - `w > c + drift_tol` → `CLOCK_FORWARD_JUMP`.
     - Otherwise **`effective_now = max(L, H, c)`**, and set `L = effective_now`.
     - Re-anchoring is permitted only within tolerance: `B = max(effective_now, w)` and `m0 = m`.
  3. **Single source.** `effective_now` is the only time value used by any expiry-sensitive decision (SR-2.7, 5.3, 5.4, 5.8, 6.x at V). It never decreases within a process, and it is always ≥ `H`.
  4. **HWM before release.** Every expiry-sensitive decision evaluated at `t` commits `H' = max(H, t)` **in the same atomic commit** as the decision record and the idempotency record (and the anchor, in Tier-A). Acceptances and rejections alike are released only after that commit. If the commit fails, the response is `UNAVAILABLE` and the outcome is not given.
  5. **Consequence.** After a restart, `effective_now ≥ H ≥ t` for every released decision time `t`. A credential durably decided expired at `t` (with `expires_at < t`) stays expired. The terminal `EXPIRED` record (SR-5.3) gives independent defense in depth. Both are required.
  6. **Tolerated rollback.** A wall-clock rollback `δ ≤ drift_tol` within a process does not change `effective_now`. A restart rollback with `w0 ≥ H − rollback_tol` starts at `B ≥ H`. In neither case can a durably decided expiry be reversed.
  7. **Leaving a fault state.**
     - `CLOCK_INVALID` → after a valid re-read.
     - `CLOCK_ROLLBACK` → when the condition clears on re-read (`w ≥ c − drift_tol` in process; `w ≥ H − rollback_tol` at start), or by an admin reset.
     - `CLOCK_FORWARD_JUMP` → by a K_A-signed admin acknowledgement, which re-anchors with a new audit record.
     - No HWM commit happens in any fault state.
  8. **Heartbeats** that commit `H = effective_now` MAY be used to shrink R-CLK-1. They are not required for rule 5.
  9. **Monotonic behaviour across suspend** is platform-specific (Q17 BLOCKER). If it lags, rule 2 gives `CLOCK_FORWARD_JUMP`, which fails closed.
- **Residual R-CLK-1 (bounded, stated).** Consider a credential that was never durably evaluated as expired, after a restart where `w0 ∈ [H − rollback_tol, true_time)`. It can be accepted up to `min(rollback_tol, true_time − H)` after its true expiry. This is not a revival of a durable decision. It is bounded by `rollback_tol`, and heartbeats reduce it. It must be named in the §9 risk record.
- Tests:
  - Positive: T-5.7-3 (restart at the tolerance boundary), T-5.7-9 (monotone property) and normal in-tolerance operation, with decisions released only after the HWM commit.
  - T-5.7-1: in-process rollback `drift_tol − ε` → `effective_now` unchanged; an earlier-expired credential is still rejected.
  - T-5.7-2: `drift_tol + ε` → `CLOCK_ROLLBACK`.
  - T-5.7-3: restart with `w0 = H − rollback_tol` → `effective_now = H`; a credential rejected at `t ≤ H` is still rejected.
  - T-5.7-4: `w0 = H − rollback_tol − ε` → `CLOCK_ROLLBACK`.
  - T-5.7-5 (revival grid): decision at `t > expires_at`, committed; crash; restart with rollback `δ` for every `δ` in {0, ε, rollback_tol/2, rollback_tol − ε, rollback_tol} → always rejected.
  - T-5.7-6: commit failure on an expiry rejection → `UNAVAILABLE`; no outcome released.
  - T-5.7-7: forward jump `drift_tol + ε` → `CLOCK_FORWARD_JUMP`; `H` unchanged.
  - T-5.7-8: N7 corpus on both `w` and `m`.
  - T-5.7-9: property test showing `effective_now` never decreases and is always ≥ `H` over random in-tolerance reading sequences.
  - T-5.7-10: ledger audit showing that for every released decision, the committed `H ≥` the decision time.
- Evidence: test logs; clock-state event log.
- Close: T-5.7-1…10 pass against V, and mutants M-C5 and M-C6 are KILLED in saved logs.

**SR-5.8 First-seen records (new).**
- Threat: DT-6, N4.
- Invariant:
  1. Key: `(purpose, issuer_key_id, credential_id)`. Value: `credential_digest` (canonical digest of the full signed credential), `first_seen_at = effective_now`, and `epoch`.
  2. A record is created only after signature and binding verification succeed, so unsigned garbage creates nothing. It is created by **insert-if-absent, in the same atomic commit** as the evaluation decision (SR-5.7(4)).
  3. Concurrent first presentations serialize on the key. Exactly one insert wins, and the others evaluate against the winner's `first_seen_at`.
  4. A re-presentation with the same digest uses the existing record. The record is never updated.
  5. The same key with a different digest → `CREDENTIAL_ID_CONFLICT`: rejected, alert raised, record unchanged. This covers ID collisions and reuse.
  6. Garbage collection is permitted only for records whose `expires_at < effective_now` at the GC commit, and that commit also commits `H ≥` that time. A collected credential stays expired forever, because `effective_now` never goes below `H`. Store rollback is handled by SR-5.2(10d) and SR-5.6.
- Positive: the first presentation creates a record; a re-presentation reuses it.
- Adversarial:
  - N parallel first presentations → one record;
  - replay → `first_seen` unchanged;
  - same ID with a different digest → `CREDENTIAL_ID_CONFLICT`;
  - attempt to GC a live credential → refused;
  - GC followed by re-presentation → expired;
  - crash between insert and response → both or neither are committed.
- Evidence: ledger and first-seen table dumps; conflict alerts.
- Close: every case passes, and mutant M-C7 is KILLED.

### Area 6 — Gateway expiry, mapping and finality

**SR-6.1 Expiry decided at the consumption point.**
- Threat: N6.
- Invariant: G evaluates permit validity at consumption, with its own clock and SR-5.4. V's mapping reads **no V clock**. It requires a G `CONSUMED` receipt that passes:
  1. the K_G signature;
  2. K_G not revoked in V's current manifest (SR-4.7b);
  3. an exact binding of `permit_id`, effect, prior attempt and fence, next attempt and fence, and `manifest_version`;
  4. `consumed_at ≤ permit.expires_at`, as signed by G.
  5. *(v5)* `consumed_at ≥ permit.issued_at` (both values are signed; no V clock is read).
  6. *(v5)* **G log order.** For receipts from the same G key, V keeps the highest `(g_log_seq, consumed_at)` seen. A receipt with a higher `g_log_seq` but a lower `consumed_at` than an earlier one is a time regression.
- The receipt must carry `consumed_at`, `g_log_seq` and `consumption_record_digest` (G-SU-1d); a missing field fails item 3.
- If 1–3 fail, the permit stays `RECONCILING` and an alert is raised.
- If 4 fails, the permit is `CONSUMED_ANOMALY(CONSUMED_AFTER_EXPIRY)` (Q13, RESOLVED BY DECISION). If 5 or 6 fails, the permit is `CONSUMED_ANOMALY(G_TIME_IMPLAUSIBLE)` or `CONSUMED_ANOMALY(G_TIME_REGRESSION)`. In every anomaly case: lineage is recorded, the effect goes to `UNKNOWN`, promotion is blocked, an admin review follows, **no mapping is performed, and retry is governed by SR-7.2(c)** (v5, F-01).
- **What V can and cannot verify (v5).** V verifies only that `consumed_at` is G-signed, bound to G's committed record, internally plausible and log-ordered. V **cannot** detect back-dating by a G (or K_G holder) that keeps its own log consistent. That is residual **R-GCLK-1**, covered only by G-SU-1a…1e evidence (Q1 BLOCKER).
- Positive: RT-G0 (v6 name for the base case): a verified, exactly bound G `CONSUMED` receipt under an unrevoked K_G, plausible and log-ordered → `CONSUMED`, then `MAPPED` once; RT-G7 (N6 reproducer with explicit T, below) → `MAPPED`; RT-G8-P: `consumed_at = expires_at` → `CONSUMED`, then `MAPPED`.
- Adversarial: one test each for a bad signature, a binding mismatch, a revoked K_G, an unknown key_id, `consumed_at > expires_at` (RT-G8), `consumed_at < issued_at`, and a log-order regression (RT-G13b).
- RT-G7 vector (integer ms, test fixture only; not a policy value): S stamps `issued_at = T`; `expires_at = T + 300 000`; G consumes with G-time `consumed_at = T + 299 000`; V runs `map_attempt` when V's `effective_now = T + 301 000`. Expected: `MAPPED`. M-G7 (a V-clock expiry check at mapping) yields `PERMIT_EXPIRED` and is killed. The test manifest sets `max_ttl[permit] ≥ 300 000` for the fixture.
- RT-G8 vector: same T; `consumed_at = T + 300 001` → `CONSUMED_ANOMALY(CONSUMED_AFTER_EXPIRY)`, effect `UNKNOWN`, no mapping.
- Evidence: mapping ledger entries, plus a per-case log with the reason code.
- Close: no divergence, and each adversarial case gets its own reason code.

**SR-6.2 Persist before release.**
- Invariant: a permit leaves V's domain (directly to G, or handed to W for relay) only after `SENT` (with `tx_count = 1`) is durably committed. Each retransmission (SR-6.4 R1) is committed as `tx_count = n+1` **in state `RECONCILING`** before transmission; `tx_count` is a transport counter only and is not an authority state (v5, F-04). `ISSUED` means the permit has never left V. S returns permits only to V. SR-2.8 applies.
- *(v6, G-06)* **First release and retransmission are independent branches** with separate operations (§5):

  | Permit state | Operation | Precondition | Commit before the external action | Behaviour |
  |---|---|---|---|---|
  | `ISSUED` | `release_permit` | not expired at `effective_now` (SR-5.3/5.4); K_S not revoked; clock OK. **No `recovery_mode` condition** | `SENT`, `tx_count = 1`, HWM, idempotency record (one commit) | transmit once (X2, §5.3) |
  | `RECONCILING` | `retransmit_permit` | `recovery_mode = R1`, **and** the manifest records evidenced G-SU-1…4 and G-SU-6 for R1 (Q1) | `tx_count = n+1`, state stays `RECONCILING`, same `episode_id` | retransmit the byte-identical permit (X3) |
  | `RECONCILING` | `retransmit_permit` | `recovery_mode ∈ {NONE, R2, R3}` | none | refused, zero external calls: `RECOVERY_MODE_NOT_SET` (NONE) or `RECOVERY_MODE_CONFLICT` (R2, R3) |
  | `ISSUED` | `retransmit_permit` | — | none | refused: `PERMIT_NOT_RELEASED` |
  | `SENT`, `RECONCILING` | `release_permit` | — | none | refused: `PERMIT_ALREADY_RELEASED` (idempotent replay of the original request returns the stored response) |
  | any terminal (`CONSUMED`, `CONSUMED_ANOMALY`, `MAPPED`, `NOT_CONSUMED_FINAL`, `EXPIRED`, `REVOKED`) | either | — | none | refused: `PERMIT_TERMINAL`, zero external calls |

- *(v5/v6)* `CONSUMED_ANOMALY` permits are never released, retransmitted, tombstone-requested or mapped, and never change to `NOT_CONSUMED_FINAL`.
- *(v6, G-01)* **Replacement permits** (new `permit_id`, fence strictly greater than every earlier fence of the effect) are created only by the `PREPARED` path of §6.2 and only on one of two independent bases: (i) the prior permit is `NOT_CONSUMED_FINAL` (SR-6.4, Q4); (ii) the prior permit is `CONSUMED_ANOMALY` **and** a new `request_retry` satisfied SR-7.2(a)(b)(c) with verified EFE — **DISABLED** until Q18 closes. Unreleased `EXPIRED`/`REVOKED` permits: v1–v5 define no replacement rule and v6 adds none (`TRACEABILITY_GAP` DOC-G1, liveness only; fail-closed).
- Positive (RT-G6-P): the commit of `SENT, tx_count = 1` precedes the observed transmission (observer timestamp joined with the ledger).
- Adversarial:
  - fault between the commit and the transmit;
  - W obtaining an `ISSUED` permit;
  - a crash after S signs but before `ISSUED`.
- Evidence: an external observer's capture joined with V's ledger.
- Close: no `permit_id` is ever observed at G or by W without a prior `SENT` in V's ledger.

**SR-6.3 No consumption or non-consumption inferred (rewritten).**
- Invariant:
  - From `SENT`, all of the following lead to `RECONCILING`: a timeout, a transport error, G unavailable, a missing or unverifiable receipt, `NOT_SEEN_NONFINAL`, `PENDING_NONFINAL`.
  - `SENT` or `RECONCILING` is left only on a verified G-signed `CONSUMED` (or `CONSUMED_ANOMALY`) or `NOT_CONSUMED_FINAL`. An R1 retransmission does **not** leave `RECONCILING` (v5, F-04).
  - While a permit of an attempt is in `SENT` or `RECONCILING`, the effect is **not advanced** (it remains in `RETRY_PREPARED`; no `OBSERVED_*`, no mapping, no promotion) and **no new permit (new permit_id) is issued for that attempt.** On `CONSUMED_ANOMALY` the effect goes to `UNKNOWN` (§6.1 E10) and no new permit is issued except under SR-7.2(c) (DISABLED, Q18). *(v6, G-04: v3–v5 said "stays `UNKNOWN`" here, which contradicted §6.1, where the effect is `RETRY_PREPARED` during the permit flow. The restriction is unchanged.)*
  - A `NOT_CONSUMED_FINAL` permit is terminal and is **never retransmitted**: the release operation refuses it locally.
- Positive: verified G `CONSUMED` → `CONSUMED`; RT-G9-P: verified `NOT_CONSUMED_FINAL` → `NOT_CONSUMED_FINAL`.
- Adversarial:
  - G unavailable for longer than the TTL;
  - unsigned "expired" response;
  - `PENDING_NONFINAL`;
  - `NOT_SEEN_NONFINAL`;
  - bad signature;
  - retransmission attempt after `NOT_CONSUMED_FINAL`.
- Evidence: ledger transitions, plus a network capture showing zero calls for the refused retransmissions.
- Close: the permit stays `RECONCILING` (or the retransmission is refused locally, without a network call) in every case. Zero new permits are issued.

**SR-6.4 Resolving `NOT_SEEN_NONFINAL` (new).**
- Threat: DT-3, CP6.
- Options, in order of preference. Each is permitted only if its precondition is evidenced:
  - **R2, tombstone request (preferred).** Precondition: G-SU-2, G-SU-4 and G-SU-5. V commits `TOMBSTONE_REQUESTED` and then sends `tombstone_request(permit_id)`, signed with K_V decision. G's answer is `CONSUMED` or `NOT_CONSUMED_FINAL`; both are final. A lost answer leads to repeating the request (idempotent at G).
  - **R1, retransmit the byte-identical permit (same permit_id).** Precondition: G-SU-1…4 and G-SU-6. Each transmission is committed first (`tx_count = n+1`, state stays `RECONCILING`, same `episode_id`). Under G-SU-3, duplicates and late originals are idempotent. R1 never ends the reconciliation episode: the effect stays `UNKNOWN` and new permits for the attempt stay refused until a verified G-signed final status (v5, F-04).
  - **R3, hold (default whenever the R1/R2 preconditions are not evidenced).** The permit stays `RECONCILING` and the effect stays `UNKNOWN`. Escalation goes to the admin domain, and the only exit is a G-signed final status.
- **Recovery mode (v5 F-03; v6 G-06, G-07).**
  1. **Episode opening is atomic.** The transition `SENT → RECONCILING` commits, in **one** atomic commit, the state `RECONCILING`, a fresh `episode_id` and `recovery_mode = NONE` (plus the idempotency record). There is no committed state in which a permit is `RECONCILING` without an `episode_id` and a mode. `NONE` behaves exactly like R3 (hold). Status queries (`reconcile_permit`, X5) are allowed in every mode and are not recovery actions.
  2. **Mode before action.** The first R1 retransmission or R2 tombstone request for a permit is preceded by a durable `set_recovery_mode(permit_id, mode, expected_state_version)` commit (CAS). The mode is chosen by V policy from the evidenced G-SU capabilities in the manifest; no request field from W can choose it. An explicit admin R3 is committed the same way.
  3. **R1/R2 disabled until evidenced.** `set_recovery_mode(R1)` requires manifest-recorded evidence of G-SU-1…4 and G-SU-6; `set_recovery_mode(R2)` requires G-SU-2, G-SU-4 and G-SU-5. Otherwise it is refused with `RECOVERY_MODE_DISABLED` and no state change. While Q1 is open no such evidence exists, so **R1 and R2 are DISABLED** and only `NONE`/R3 occur.
  4. **Immutable within the episode.** `NONE → R1 | R2 | R3` happens at most once per episode. After that the mode is immutable until a verified G-signed final status (`CONSUMED`, `CONSUMED_ANOMALY`, `NOT_CONSUMED_FINAL`) ends the episode. R1 ↔ R2 and R3 → R1/R2 are refused with `RECOVERY_MODE_CONFLICT`. No mode-transition protocol is specified in R5c; any such protocol needs a spec revision with its own safety argument and evidence.
  5. **Operations bound to the mode.** `retransmit_permit` requires R1; `request_tombstone` requires R2 (and its marker commit). Any other mode is refused **before any external call** (zero network calls, recorded): `RECOVERY_MODE_NOT_SET` for `NONE`, `RECOVERY_MODE_CONFLICT` otherwise. The first release (`release_permit` from `ISSUED`) has no mode condition (SR-6.2).
  6. **Concurrency.** Recovery workers serialize on the permit's `state_version`: exactly one `set_recovery_mode` commits; every other gets `STALE_VERSION` or `RECOVERY_MODE_CONFLICT` and makes no external call. The same applies to concurrent `retransmit_permit` / `request_tombstone`.
  7. **Restart.** The mode and `episode_id` are in the V ledger, so every restart path (CP6, CP10, CP19, CP21) recovers the same values; restart never resets or re-chooses a mode. A `RECONCILING` record with an unreadable or missing mode or `episode_id` → frozen + alert (`RECOVERY_MODE_LOST`), never re-chosen.
  8. Recovery mode never affects SR-7.2: whatever the mode, the effect is not advanced until a final status.
- **Never:**
  - a different `permit_id` for the same attempt while it is ambiguous;
  - re-signing;
  - retransmission after `NOT_CONSUMED_FINAL`;
  - inferring finality from expiry, a timeout or `NOT_SEEN_NONFINAL`.
- After `NOT_CONSUMED_FINAL`, a replacement permit uses a new `permit_id` and a `next_fence` strictly greater than any fence used before for that effect (Q4, V side, RESOLVED BY DECISION). G-side fence enforcement is part of Q1. The only other replacement basis is `CONSUMED_ANOMALY` + verified EFE, which is DISABLED (SR-6.2, SR-7.2(c), Q18).
- Positive: R3 hold until a G-signed final status arrives, then the matching final state. With evidenced G-SU: R2 returns a final status, and R1 yields exactly one consumption.
- Tests:
  - CP6 crash;
  - delayed original arriving after an R2 tombstone → refused by G;
  - delayed original arriving after an R1 retransmission was consumed → the original `CONSUMED` is returned, with one execution;
  - N concurrent duplicate deliveries → one consumption;
  - concurrent query and delivery → serialized; never `NOT_CONSUMED_FINAL` followed later by `CONSUMED`;
  - V attempts a retransmission after a tombstone → refused locally;
  - W replays a captured tombstoned permit → G refuses;
  - R3: neither precondition met → V never leaves `RECONCILING` without a final signed status;
  - RT-R0 (positive control; needs an R2-enabled test manifest and a G test double, so it proves V-side logic only): mode R2 committed once → tombstone request sent → final status → episode ends with the mode recorded unchanged;
  - RT-R1: mode R1 committed, then `request_tombstone` → `RECOVERY_MODE_CONFLICT`, zero external calls, mode unchanged;
  - RT-R2: mode R2 committed, then `retransmit_permit` → `RECOVERY_MODE_CONFLICT`, zero external calls, mode unchanged;
  - RT-R5 (v6): `ISSUED` permit, any mode configuration → `release_permit` succeeds: `SENT`, `tx_count = 1`, one transmission (the first release is not subject to R1);
  - RT-R6 (v6): `RECONCILING` with mode `NONE`, R2, R3 (three cases) → `retransmit_permit` refused (`RECOVERY_MODE_NOT_SET` / `RECOVERY_MODE_CONFLICT` / `RECOVERY_MODE_CONFLICT`), zero external calls, `tx_count` unchanged;
  - RT-R7-P (v6, positive control): `SENT` + timeout → one commit yields `RECONCILING`, a new `episode_id`, `recovery_mode = NONE`;
  - RT-R7 (v6): crash injected at every write boundary of the episode-opening commit → after restart the permit is either `SENT` (no episode fields) or `RECONCILING` with both fields; never `RECONCILING` without them;
  - RT-R8 (v6): manifest without G-SU evidence → `set_recovery_mode(R1)` and `set_recovery_mode(R2)` refused `RECOVERY_MODE_DISABLED`, no state change, zero external calls;
  - RT-R3: crash at CP19 (after `set_recovery_mode` commit, before the first external action), CP6, CP10 and CP21 → after restart the same mode and `episode_id`; the other mode is refused; restart never resets the mode;
  - RT-R4: two workers race `set_recovery_mode(R1)` and `set_recovery_mode(R2)` on the same `state_version` → exactly one commits; the loser makes zero external calls;
  - RT-G12-P (positive control): R1 retransmission is committed (`tx_count` n → n+1) and sent;
  - RT-G12: after an R1 retransmission, the permit state is `RECONCILING` with the same `episode_id`, the effect is `UNKNOWN`, and a new-permit request and a retry request for the attempt are both refused (`ATTEMPT_AMBIGUOUS`).
- Evidence: V ledger (`SENT`, `tx_count`, `recovery_mode`, `episode_id`, `TOMBSTONE_REQUESTED`), G status receipts, network capture (external call count per request), and the external execution count.
- Close: the R3 tests and RT-R1…R8 pass against V (required). The R1 and R2 tests pass against a **real** G build with saved G-SU evidence before R1 or R2 is enabled; a G test double never enables them. Until then R1 and R2 stay DISABLED, and Q1 stays a gate item.

### Area 7 — Idempotency, UNKNOWN, independence, promotion

**SR-7.1 Single use and fences.**
- Invariant:
  - Each `permit_id` and each `lease_id` is consumed at most once (G-SU / SR-2.7(4)), and V mirrors this.
  - At most one consumption per `(effect, prior_attempt, prior_fence)`, enforced by G (part of Q1).
  - Fences strictly increase across all permits and leases of an effect (Q4, V side).
- Positive: one permit or lease is consumed once, with a strictly higher fence than its predecessor.
- Adversarial: replay a consumed permit or lease; two permits for the same prior fence.
- Evidence: executor-signed statuses, plus V's fence ledger.
- Close: the executor rejects both with signed statuses, and V has one mapping.

**SR-7.2 UNKNOWN rules (strengthened).**
- Invariant:
  - `DISPATCHED/UNKNOWN → OBSERVED_*` requires a verified receipt that:
    - is signed by the dispatched provider's key, with the key **classed IND-1** (SR-7.3);
    - is bound to a lease V issued for that attempt (SR-2.7), or, for a Gateway attempt, to the consumed permit.
  - `UNKNOWN → RETRY_PREPARED` requires all of:
    - (a) a signed TRY receipt with status `FAILED/NOT_SUBMITTED` from an IND-1 TRY key;
    - (b) *(v6, G-02: exact list)* every permit of the attempt is `NOT_CONSUMED_FINAL`, `EXPIRED` or `REVOKED` (the last two only if never released), or `CONSUMED_ANOMALY` **subject to (c)**; every lease of the attempt is `NOT_EXECUTED_FINAL`, `EXPIRED` or `REVOKED` (unreleased). A permit or lease in `SENT`, `RECONCILING`, `RELEASED` or with an unverifiable status fails (b);
    - (c) *(v5 F-01; v6 G-03)* **if any permit of the attempt is `CONSUMED_ANOMALY` (any reason: `CONSUMED_AFTER_EXPIRY`, `CONSUMED_UNDER_REVOKED_KEY`, `G_TIME_IMPLAUSIBLE`, `G_TIME_REGRESSION`)**: verified execution-final evidence (EFE) that meets **every** element of the EFE contract below, or completion of a separately specified recovery protocol that makes retry safe. Neither is specified in R5c (**Q18 BLOCKER**). Until Q18 closes, (c) cannot be met: anomaly retry and anomaly replacement are **DISABLED** and `request_retry` returns `REJECTED / ANOMALY_EXECUTION_UNRESOLVED`.
  - **EFE contract (v6; v7 design for EFE-1…EFE-8).** v7 specifies the requirements below. It does **not** name the issuer, its key or its custody domain: that is an owner decision (Q18). Until Q18 closes with evidence, `efe_enabled` is false in every production manifest and every EFE operation is refused.

    | # | Element | Requirement (v7) | Status |
    |---|---|---|---|
    | EFE-1 | Issuer and trust anchor | The issuer is a principal named in the K_A-signed manifest with its own Ed25519 key (`purpose = efe`, `key_id`, `issuer_id`, `custody_domain`, `efe_for = [resource_id…]`, `independence_evidence = [§4 evidence ids]`). The manifest is the only trust anchor; no TOFU. | design specified; issuer identity NOT DECIDED (Q18) |
    | EFE-2 | Trust boundary / independence | `custody_domain(issuer)` differs from the custody domain of: W; G; S; V; every provider whose manifest entry has execution or attestation capability for any `resource_id` in `efe_for`; and the resource authority itself. For each excluded domain the manifest lists §4 evidence that the issuer's boundary holds against it. Any missing evidence, unknown domain or equality → refuse `EFE_ISSUER_NOT_INDEPENDENT`. | design specified; evidence absent (Q18, Q11) |
    | EFE-3 | Binding and verification | Payload, canonical bytes per SR-2.2 with type tag `aios.efe.v1`: `{efe_id, issuer_id, key_id, effect_id, attempt_id, permit_id, fence, resource_id, consumption_record_digest, journal_checkpoint_digest, refusal_record_digest, issued_at, expires_at}`. V verifies: Ed25519 signature with the manifest key for `key_id`; `purpose = efe`; `issuer_id` matches the key entry; `resource_id ∈ efe_for`; every binding equals V's records for the anomaly permit. Mismatch → `EFE_BINDING_MISMATCH`. | design specified |
    | EFE-4 | Anti-replay and single use | `efe_id` unique per issuer; first-seen per SR-5.8; one EFE yields at most one replacement, and one anomaly permit accepts at most one EFE (atomic rule below). | design specified |
    | EFE-5 | Scope of non-execution | `journal_checkpoint_digest` names a checkpoint of the protected resource's authoritative journal, signed by the resource's journal key listed in the manifest, showing no execution for `(permit_id, fence)` up to that checkpoint. A statement about G alone is insufficient. | design specified |
    | EFE-6 | Future non-execution | `refusal_record_digest` names a durable refusal record signed by the protected resource for `(permit_id, fence)` (the resource will refuse that permit and fence forever). V verifies the refusal record's signature with the resource key in the manifest. | design specified; resource support NOT EVIDENCED (Q18) |
    | EFE-7 | Manifest binding, revocation and expiry (v8, J-04) | The transaction pins manifest version `m` at step L. Manifest loads run through the commit serializer, so `m` cannot change before S6b. Inside the serializer V re-verifies the EFE signature with the key that `m` lists for `key_id`, checks purpose, `issuer_id`, `efe_for`, revocation of the issuer key and of the resource keys under `m`, and `expires_at` at `effective_now`. The pre-check outside the serializer is only a filter and is never relied on. The EFE use record stores `m`. Revoked, rotated-away or expired → `EFE_REVOKED` / `EFE_EXPIRED` | design specified |
    | EFE-8 | Conflict | Before use: a second different EFE for the same anomaly permit → `EFE_CONFLICT`, refused, alert; EFE contradicted by IND-1 execution evidence → refused, effect stays `UNKNOWN`. **After `RETRY_PREPARED` was committed (v8, J-05): NO PROTOCOL — BLOCKED (Q18).** Handling of the created replacement permit, a dispatched or executed replacement, and the effect state is not specified; alert + promotion block is not a protocol. While this is open, `efe_enabled` must stay false, including under any scoped lift (§9 item 13) | BLOCKED |

  - **Atomic EFE use (v7, H-02).** Operation `request_retry_with_efe` (§5; DISABLED while `efe_enabled = false`). Steps:
    1. Outside the serializer (optional pre-filter only): parse; may check signatures and static bindings. No result of this step is relied on.
    2. Inside the commit serializer (SR-5.2(12)), in step L: pin manifest version `m`; re-read the anomaly permit, effect state and version, the EFE first-seen and use records; verify the EFE signature, bindings, revocation and expiry **under `m`** (EFE-7); check SR-7.2 (a)(b) and EFE-1…8; any failure → refusal, clean abort, no file created.
    3. In the **same** transaction (one segment, one HWM commit): insert the EFE use record (unique key `(issuer_id, efe_id)`), insert the replacement record (unique key: the anomaly `permit_id`), commit `UNKNOWN → RETRY_PREPARED` with `expected_state_version`, the idempotency record and the HWM.
    4. Release the response only after S6b.
    There is no separate "reserved" state, so verify → consume → `RETRY_PREPARED` cannot be split by a crash: before the commit point nothing exists (retry is processed fresh); after it all three exist (the stored response is returned). Concurrent requests with the same EFE or for the same anomaly permit serialize; exactly one commits; the others get `EFE_ALREADY_USED` or `EFE_CONFLICT` with no state change. If V cannot establish the atomic commit (store or serializer not in OK state) or the issuer's independence evidence → refuse; never retry on partial evidence.
  - **Never EFE:** an admin review or approval; a timeout; the absence of a receipt or status; `NOT_SEEN_NONFINAL`; G's consumption record, receipt or any G status; an IND-0 claim; a TRY `FAILED/NOT_SUBMITTED` receipt.
  - `CONSUMED_ANOMALY` is final **for consumption** (G recorded a consumption) and is **not** evidence of non-execution. (a) + (b) never suffice while (c) applies.
  - While (c) is unmet, the effect stays `UNKNOWN` and no new permit or lease is issued for that attempt (`ATTEMPT_AMBIGUOUS`).
  - **Resource-trust limit (v8, J-05).** EFE-5 and EFE-6 rest on signatures by the protected resource itself. A compromised resource can sign a refusal and still execute (R-EFE-RES). No independent mechanism is specified; Q18 cannot close until either an independent mechanism (one that does not rely on the resource's own statements) is specified and evidenced, or a named risk owner signs an acceptance of R-EFE-RES. Ed25519 alone does not address this.
  - *(v6 said: no IPC operation accepts EFE, DOC-G2.)* v7 defines `request_retry_with_efe` and CP22 (design only, H-02). It stays DISABLED: no production manifest may set `efe_enabled` until Q18 closes with evidence.
  - No other path leaves `UNKNOWN`. There is **no `UNKNOWN → OBSERVED_SUCCESS` without IND-1 signed evidence.**
- Positive: an IND-1, lease-bound receipt → `OBSERVED_*`; RT-A0: an IND-1 TRY `NOT_SUBMITTED` receipt plus `NOT_CONSUMED_FINAL` for every permit → `RETRY_PREPARED` (positive control for RT-A1/A2).
- Adversarial:
  - timeout; HTTP error; unsigned receipt; wrong signer;
  - IND-0 receipt;
  - a retry while a permit or lease is `RECONCILING`;
  - RT-A1: permit `CONSUMED_ANOMALY(CONSUMED_AFTER_EXPIRY)` + IND-1 TRY `FAILED/NOT_SUBMITTED` + every other permit/lease final → retry refused, `ANOMALY_EXECUTION_UNRESOLVED`, effect `UNKNOWN`, zero permits issued;
  - RT-A2: as RT-A1 with `CONSUMED_ANOMALY(CONSUMED_UNDER_REVOKED_KEY)`;
  - RT-A3: `request_dispatch` / new permit for the attempt of an anomaly permit → `ATTEMPT_AMBIGUOUS`;
  - RT-A4: `map_attempt` on a `CONSUMED_ANOMALY` permit → refused, `CONSUMED_ANOMALY_NOT_MAPPABLE`;
  - RT-A1 and RT-A2 also run with an admin-review record present: still refused (admin review is not EFE);
  - RT-A5 (v6): anomaly permit + each of {admin approval, timeout elapsed, no receipt, `NOT_SEEN_NONFINAL`, G's consumption receipt, IND-0 claim} presented as justification → `request_retry` refused, `ANOMALY_EXECUTION_UNRESOLVED`, zero permits;
  - RT-A6-P (v6, positive control): a `RECONCILING` permit receiving a verified `NOT_CONSUMED_FINAL` → `NOT_CONSUMED_FINAL`;
  - RT-A6 (v6): a `CONSUMED_ANOMALY` permit later receiving a verified `NOT_CONSUMED_FINAL` (or a tombstone answer) → permit stays `CONSUMED_ANOMALY`, alert `G_STATUS_CONFLICT`, effect `UNKNOWN`, no replacement;
  - RT-A7 (v6): `retransmit_permit`, `request_tombstone` or `release_permit` on a `CONSUMED_ANOMALY` permit → refused `PERMIT_TERMINAL`, zero external calls;
  - RT-A8 (v6, positive control for the replacement path after `NOT_CONSUMED_FINAL`): `NOT_CONSUMED_FINAL` + IND-1 TRY `NOT_SUBMITTED` → `RETRY_PREPARED` → new `permit_id` with a strictly greater fence.
  - RT-A9-P (v7, positive control; runs only on a **test** manifest with `efe_enabled = true` and fixture keys; never evidence for Q18): valid EFE → one commit with EFE use record, replacement record and `RETRY_PREPARED`; response after S6b;
  - RT-A9 (v7): the same EFE submitted by N concurrent requests, and again after restart → exactly one `RETRY_PREPARED`; others `EFE_ALREADY_USED`; one replacement permit at most;
  - RT-A10 (v7): crash injected at every boundary L…S7 of the EFE transaction → after restart either none or all of {EFE use record, replacement record, `RETRY_PREPARED`} exist; never a partial subset;
  - RT-A11 (v7): issuer custody domain equal to W, G, S, V, an execution-capable provider, or the resource authority; or independence evidence missing → `EFE_ISSUER_NOT_INDEPENDENT`;
  - RT-A12 (v7): two different valid EFEs for the same anomaly permit (concurrent and sequential) → one replacement; the other `EFE_CONFLICT` + alert;
  - RT-A13 (v7): production manifest (`efe_enabled = false`) + a valid EFE → `EFE_DISABLED`; no state change;
  - RT-A14 (v8): EFE pre-verified under manifest `m1`; manifest `m2` (revoking the EFE key, or rotating it) loaded before the transaction's L → inside the serializer the EFE is evaluated under `m2` → `EFE_REVOKED` / signature failure; the EFE use record of an accepted EFE records the manifest version used.
- Evidence: per-case log (receipt digest, signer key_id, independence class, effect state before and after) (v4 E-02).
- Close: the matrix passes against V.

**SR-7.3 Provider independence classification, Q11 normative part (new).**
- Threat: DT-4.
- Invariant:
  - V classes each provider and TRY key from the manifest `custody_domain` (KO-5).
    - **IND-1** iff the custody domain is a principal separated from W, with saved §4 evidence for that boundary, and the (key, W) pair is refused in the SR-1.2 matrix.
    - Otherwise **IND-0**, including an unknown custody domain.
  - A cryptographically valid IND-0 receipt proves **only** that the holder of that key made the claim. V records it as a `PROVIDER_CLAIM` annotation (digest and lineage) and makes **no effect-state transition**, whether the claim is success or failure.
  - W cannot influence the classification (closed schema; manifest signed with K_A).
- Positive: an IND-1 receipt → `OBSERVED_*`.
- Adversarial:
  - valid IND-0 success receipt → state unchanged, claim recorded;
  - valid IND-0 failure receipt → unchanged;
  - manifest entry without `custody_domain` → IND-0;
  - W sends classification fields → schema rejection.
- Evidence: manifest excerpt with `custody_domain` per key, the §4 evidence reference for each IND-1 domain, per-case logs, and the M-P1 mutation log (v4 E-02).
- Close: every case passes, and mutant M-P1 is KILLED.

**SR-7.4 Promotion requires independent verification (new).**
- Threat: DT-4, N10.
- Invariant: promotion (any grant of downstream trust, for example `VERIFIED_DIGITAL`, merge or release) requires all of:
  - (i) `OBSERVED_SUCCESS` from IND-1 evidence;
  - (ii) independent verification evidence from a principal that is neither W nor the provider. This could be V running deterministic checks on digest-referenced artifacts, or an independent verifier principal holding its own key, IND-1 with respect to both W and the provider;
  - (iii) complete bindings: effect, attempt, lease or permit, artifact digests.
- The mechanism for (ii) is **not specified** in R5c (Q15 BLOCKER). Until it is, **promotion is BLOCKED for all effects.** The W = provider case (IND-0) is additionally BLOCKED for `OBSERVED_SUCCESS` (Q11 BLOCKER).
- Positive: once Q15 is defined, promotion with (i)–(iii) is allowed.
- Adversarial: promotion with only a provider receipt; promotion with IND-0; promotion with caller-chosen secrets (N10).
- Evidence: refusal logs with reason codes, the M-P2 mutation log, and (after Q15) the independent-verification artifacts with digests (v4 E-02).
- Close: refusals logged, and M-P2 KILLED. Full closure requires Q15.

### Area 8 — Worker compromise model

Assume arbitrary code execution as UID_w.

| Attacker CAN | Attacker CANNOT (if §3 and §4 hold) |
|---|---|
| Run any code as UID_w; read the public manifest and its own effects | Read or use any private key (SR-1.2) |
| Send any IPC-1 request (rate-limited) | Alter V's code, imports, env, memory or clock (SR-1.1, SR-5.1) |
| Submit false observations (no state change without IND-1 evidence) | Write authority state, the HWM, first-seen or lease records (SR-1.3) |
| Delay or drop relayed messages (denial of service) | Supply time, keys, secrets, paths, signers or a custody class (SR-2.2, SR-7.3) |
| Relay G, provider and TRY receipts | Self-declare provider, principal, attempt or fence (SR-2.5) |
| If W *is* the provider: sign receipts. They are recorded as IND-0 claims only (SR-7.3) | Have V accept a provider execution that had no V-issued lease (SR-2.7) |
| Present a lease it holds, within the lease's scope | Obtain an `ISSUED` permit or an unreleased lease (SR-2.8, SR-6.2) |
| Observe timing and error codes | Revive, replay or double-consume permits or leases (SR-5.3, 5.7, 6.3, 7.1); turn a self-signed receipt into `OBSERVED_SUCCESS` or promotion (SR-7.3, 7.4) |

Residuals, out of scope for this boundary:
1. An IND-1 provider that is itself malicious can sign false receipts. Only SR-7.4 mitigates this (BLOCKED, Q15).
2. Compromise of the kernel, hypervisor or root.
3. Compromise of the admin domain.
4. The bounded clock residual R-CLK-1 (SR-5.7).
5. Store-level rollback in Tier-L (SR-5.6).

**SR-8.1 Worker-compromise suite.**
- Threat: arbitrary code execution as UID_w (Area 8).
- Invariant: every row of the CANNOT column holds while W runs arbitrary code.
- Positive: every row of the CAN column succeeds (the suite is not refusing everything by misconfiguration).
- Adversarial: one test per CANNOT row, run as UID_w, using the SR named in that row.
- Evidence: a single suite log with the SR-9.4 header, one entry per row (row, SR, result, reason code).
- Close: every row is refused, in a log with the SR-9.4 header.

### Area 9 — CI and artifact provenance

**SR-9.1 Domain separation.**
- Invariant:
  - Candidate-controlled code (the checkout, `conftest.py`, `sitecustomize.py`, `.pth`, scripts, actions referenced by the candidate) runs **only** in the candidate domain.
  - V and S jobs never check out the candidate source into an importable path, and never execute it.
- Threat: N1, N2 (code injection through CI), poisoned candidate.
- Positive: an unmodified candidate gets the same V/S decision trace as the baseline.
- Adversarial: a candidate commit that modifies `core/`, adds `sitecustomize.py`, `conftest.py` or a `.pth` file, or modifies the workflow files the candidate can influence. V and S behaviour must be unchanged.
- Evidence: the workflow files (with hashes), V/S job import paths, and both decision traces with a diff.
- Close: an adversarial-commit run is logged with an identical V/S decision trace.

**SR-9.2 Pinned trusted artifacts and digests.**
- Invariant:
  - V and S run a trusted artifact identified by digest and built from reviewed source. They never run the candidate's checkout.
  - Data moves between jobs only as artifacts named by digest, and the receiving job verifies the digest before use.
  - Candidate and V/S jobs share no writable workspace, cache, tool directory or volume that holds V/S executables or config (otherwise §4 row 7 is lost).
- Positive: an untampered artifact passes digest verification and is used.
- Adversarial: tamper with an artifact between jobs (digest mismatch → refusal); poison a shared cache.
- Evidence: digest-verification log, cache and volume configuration audit, poisoning-test log.
- Close: the tampered artifact is refused, and the cache is not shared (a configuration audit plus a poisoning test).

**SR-9.3 No secrets in the candidate domain.**
- Invariant: no private key, credential for a key store, or authority secret is present in the env, files or mounted secrets of the candidate job.
- Positive: V and S jobs can reach their own key stores (the scan is not vacuous).
- Adversarial: a candidate step that dumps its env, the filesystem and its metadata endpoints.
- Evidence: the dump digest, the scanner and its fingerprint list (hashes), and the hit report.
- Close: the dump contains no secret material, verified by scanning the dump for known key ids and fingerprints.

**SR-9.4 Evidence header and non-root tests.**
- Every boundary-evidence log begins with a header containing:
  - runner identity (an independent runner, not the authoring agent);
  - date and time and their source;
  - repository and commit;
  - the trusted artifact digest;
  - the test-file hashes;
  - the command line;
  - the uid, gid and supplementary groups of each process;
  - the manifest version.
- Boundary tests run with **two or more distinct non-root UIDs and no sudo**.
- Root-only tests are tagged and never counted as boundary evidence.
- Positive: a log produced by the independent runner contains every header field, and a validator accepts it.
- Adversarial: logs missing any header field, produced by the authoring agent, run as root, or with a sudo-capable UID are rejected by the validator and not counted.
- Evidence: the header validator (with hash) and its output over the evidence set.
- Close: a full boundary suite run with zero skips among the boundary tests, under that header.

### Area 10 — Failure behaviour

| Condition | Required behaviour | Must NOT happen |
|---|---|---|
| V down / IPC fails | No dispatch, lease, retry, observation or promotion. Committed state unchanged. | In-process fallback (SR-1.4); W-local decisions |
| S / key store down | No new permits or approvals; `SIGNER_UNAVAILABLE` | V or W loading K_S; unsigned permits |
| Clock reading invalid | `CLOCK_INVALID`; fail closed (N7) | A silent default value |
| `CLOCK_STATE_UNAVAILABLE` (HWM missing, torn, corrupt, gap or mismatch) | Expiry-sensitive operations refused until a K_A admin re-provision with a new epoch | Fallback to an archived or temp generation; re-initialising from the wall clock |
| `CLOCK_ROLLBACK` | Expiry-sensitive operations refused | Revival (N5, DT-2) |
| `CLOCK_FORWARD_JUMP` | Expiry-sensitive operations refused; HWM not advanced | Persisting the jumped HWM |
| HWM / anchor commit fails (Tier-A anchor down) | `UNAVAILABLE`; no outcome released | Releasing an outcome before the commit (SR-2.8) |
| Manifest missing / invalid / older | Last good manifest until its `not_after`, then fail closed | TOFU; accepting an older version |
| G manifest stale | G consumes nothing (SR-4.6) | Consumption under a stale manifest |
| Gateway down before release | Permit stays `ISSUED`, then `EXPIRED` at `effective_now` (never released) | Releasing after expiry |
| No response / `NOT_SEEN_NONFINAL` / `PENDING_NONFINAL` after `SENT` | `RECONCILING`; effect `UNKNOWN`; SR-6.4 R2/R1 only with evidenced G-SU, otherwise R3 | Inferring `EXPIRED` or `NOT_CONSUMED_FINAL`; a new permit_id for the attempt |
| G receipt unverifiable / revoked key / binding mismatch | `RECONCILING` + alert | Mapping; terminal refusal; acceptance on signature alone |
| G `CONSUMED` with `consumed_at > expires_at`, `consumed_at < issued_at`, a G log-order regression, or under revoked K_S | `CONSUMED_ANOMALY`; effect `UNKNOWN`; promotion blocked; review; retry and new permits for the attempt refused without EFE (SR-7.2(c), Q18) | Normal mapping to success; a retry or new permit justified by TRY `NOT_SUBMITTED` + final statuses alone |
| Provider down / lease expired without a receipt | Effect `UNKNOWN`; lease `RECONCILING`; signed lease-status query | Inferring failure or non-execution; a second lease for the attempt |
| Receipt with unknown `lease_id` | `UNSOLICITED_EXECUTION` alert; no state change | Accepting it as an observation |
| Second distinct receipt for a lease | `DUPLICATE_EXECUTION`; effect `UNKNOWN` | Choosing one silently |
| IND-0 receipt | `PROVIDER_CLAIM` annotation only | Any `OBSERVED_*` transition or promotion |
| L5 store write fails | No committed response; idempotent retry | Success before the commit |
| *(v5)* Recovery-mode request conflicts with the persisted mode | `RECOVERY_MODE_CONFLICT`; state unchanged | Any external call; switching the mode |
| *(v5)* HWM anchor ahead of `current` and temp not an exact match | `CLOCK_STATE_UNAVAILABLE` | Adopting the temp or an archive |
| *(v6)* `request_retry` with a `CONSUMED_ANOMALY` permit, whatever else is presented | `REJECTED / ANOMALY_EXECUTION_UNRESOLVED`; effect `UNKNOWN` | A replacement permit; treating admin review, timeout, absent receipt or a G record as EFE |
| *(v6)* Verified G `NOT_CONSUMED_FINAL` for a permit already `CONSUMED_ANOMALY` | Permit unchanged; alert `G_STATUS_CONFLICT` | Overwriting the anomaly; a replacement on that basis |
| *(v6)* `set_recovery_mode(R1|R2)` without evidenced G-SU | `RECOVERY_MODE_DISABLED`; no state change | Any external call |
| *(v7)* Pending/committed segment missing, orphan, truncated, corrupt, duplicate, ahead of HWM; HWM referencing a missing segment | SR-5.2(11) LR-1…LR-13: referenced-and-broken → `CLOCK_STATE_UNAVAILABLE`; unreferenced → quarantine | Parsing an unreferenced segment as authority; deleting evidence; guessing a recovery |
| *(v7)* Concurrent HWM commits / failure inside the serializer | SR-5.2(12): serialized L…S6b; abort before S0a clean; failure at or after S0a fail-stop | Two commits on one base or `seq`; a release from an aborted transaction; continuing after a mid-commit failure |
| *(v7)* EFE request when EFE is disabled, the issuer is not independent, or the atomic commit cannot be established | refused (`EFE_DISABLED`, `EFE_ISSUER_NOT_INDEPENDENT`, `UNAVAILABLE`) | Any `RETRY_PREPARED` or replacement |

**SR-10.1 Failure-behaviour suite.**
- Invariant: every row of the table above holds.
- Positive: with no fault injected, the normal path succeeds for each row's operation.
- Adversarial: one fault-injection test per row, asserting the required behaviour and the absence of the forbidden behaviour.
- Evidence: one log per row with the SR-9.4 header (fault, injected at, observed behaviour, forbidden-behaviour check).
- Close: one saved log per row.

### Mutation and regression requirements

**SR-M.1 X06 — TRY receipt TTL bound (dedicated).**
- Mutation X06 (`review2-support/extra_mut.py`): in `core/try_operation_receipt.py`, the condition
  `or record["expires_at"] - record["issued_at"] > _MAX_TTL` is deleted, which removes the maximum-TTL check (SR-5.4b).
- Positive: RT-X06-1 and RT-X06-3 (accepted on the original code).
- Adversarial: RT-X06-2 and RT-X06-4.
- Required tests, one assertion each:
  - RT-X06-1: TTL = `_MAX_TTL` (at the boundary) and not expired → accepted.
  - RT-X06-2: **TTL = `_MAX_TTL + ε`, not expired → rejected.** This is the test that must kill X06.
  - RT-X06-3: a receipt within its TTL at `now = expires_at` → accepted (expiry boundary under policy (d)).
  - RT-X06-4: `now = expires_at + ε` → rejected.
- Why only RT-X06-2 kills X06: tests 3 and 4 exercise the expiry check, which X06 does not touch. Under the mutant, a not-yet-expired receipt with an oversized TTL is wrongly accepted, so only RT-X06-2 detects the mutant.
- Evidence: a mutation-run log with the SR-9.4 header recording `mutation_id=X06`, the test id that killed it (RT-X06-2), the failure reason (expected rejection, got acceptance), and the source and test hashes. **A green full suite is not accepted as mutation evidence.**
- Close: X06 is KILLED by RT-X06-2 in a saved log.

**SR-M.2 X10 — disposition.**
- Exact mutation X10 (`extra_mut.py`, target `core/effect_authority.py` in the R5b patch, function `gateway_retry_dispatch`):
  - The original code is the mapping-boundary call `check_pinned_permit(stored_permit)`. Under R5-A it checks the pinned signature *and* the permit validity window against `authority_now()`.
  - The mutant wraps that call in `try/except ValueError` and swallows the exception when its message contains `"not finite"`.
  - Effect: when the L6 clock is non-finite at mapping, the clock-validity check is bypassed and the mapping proceeds.
- **On the R5b code:** OPEN. The mutant survived (reported in chat only).
- **Under v2:** the mapping performs no V-clock expiry check (SR-6.1), so the targeted clock-error path does not exist in a conformant implementation. Status: **OBSOLETE / NOT APPLICABLE (v2 design)**. It is **not** recorded as KILLED.
- Positive: on R5b code with a finite clock, the mapping proceeds as before.
- Adversarial: RT-X10-legacy (non-finite clock at mapping) under the X10 mutant.
- Evidence: (R5b) mutation log with the SR-9.4 header naming X10 and RT-X10-legacy; (v2+) the retirement record.
- Transitional requirement: until the mapping is re-implemented per SR-6.1, the current code needs a regression test, RT-X10-legacy (non-finite clock at mapping → rejected, effect unchanged). Once SR-6.1 code lands, RT-X10-legacy and the X10 mutant are retired, and the reason is recorded.
- Close: (on R5b code) X10 is KILLED by RT-X10-legacy in a saved log. (v2) After P2-e, the retirement record names the commit that removed the path and the SR-M.3 replacements M-G1…M-G4 and M-G7. X10 is never reported as KILLED against v2 code.

**SR-M.3 Mutations for the v2+ mapping, permit, clock, lease and independence rules.** Each mutation has its own regression test and its own reason code. Signature, binding, revocation, persistence, clock, finality, lease and independence are never merged into one test.
- Positive: every RT in the table passes on the unmutated implementation (otherwise a kill is meaningless).
- Adversarial: each mutant applied alone, the named RT run against it.
- Evidence: one mutation log per row with the SR-9.4 header (mutation id, mutant diff hash, killing test id, failure reason, source and test hashes). A green full suite is not accepted.

Conventions (v6, G-14): "Expected (correct implementation)" gives the state, then the caller status and `reason_code` for IPC operations (status `REJECTED` unless stated), or the ledger/alert reason for V-internal operations. "Positive control" must pass on the unmutated implementation in the same run; for an over-strict mutant the killing test is itself the positive path and the adversarial counterpart is named instead. **Execution status of every row: TEST_SPECIFIED. No mutant has been run; none is KILLED.**

| Mutation | Mutated behaviour | Killing test | Expected (correct implementation) | Positive control |
|---|---|---|---|---|
| M-G1 | Accept a G receipt whose signature fails | RT-G1: corrupted signature | permit `RECONCILING`; alert; `G_SIGNATURE_INVALID` | RT-G0 |
| M-G2 | Skip the binding comparison | RT-G2: fence mismatch | `RECONCILING`; `G_BINDING_MISMATCH` | RT-G0 |
| M-G3 | Ignore K_G revocation | RT-G3: revoked K_G | `RECONCILING`; `G_KEY_REVOKED` | RT-G0 |
| M-G4 | Treat a mapping-commit failure as success | RT-G4: injected failure; retry | not `MAPPED` after failure; mapped exactly once on retry; `MAPPING_NOT_DURABLE` | RT-G0 |
| M-G5 | Timeout after `SENT` → `EXPIRED` / `NOT_CONSUMED_FINAL` | RT-G5: timeout | `RECONCILING` (episode opened, mode `NONE`); `G_NO_RESPONSE` | RT-G0 |
| M-G6 | Release before the `SENT` commit | RT-G6: crash after release | violation detected by the observer join; `RELEASE_BEFORE_COMMIT` | RT-G6-P = SR-6.2 Positive (commit precedes transmit) |
| M-G7 | V-clock expiry check at mapping (N6 regression) | RT-G7 (SR-6.1 vector: T, T+299 000, T+301 000) | `MAPPED` (mutant: `PERMIT_EXPIRED`) | over-strict: RT-G7 is the positive path; counterpart RT-G8 |
| M-G8 | Accept `consumed_at > expires_at` | RT-G8: `consumed_at = T+300 001` | `CONSUMED_ANOMALY(CONSUMED_AFTER_EXPIRY)`; effect `UNKNOWN`; no mapping; `G_CONSUMED_AFTER_EXPIRY` | RT-G8-P |
| M-G9 | Treat `NOT_SEEN_NONFINAL` as final | RT-G9 | `RECONCILING`; no new permit; `G_STATUS_NONFINAL` | RT-G9-P = SR-6.3 Positive (verified `NOT_CONSUMED_FINAL` → final) |
| M-G10 | Retransmit after `NOT_CONSUMED_FINAL` | RT-G10 | refused locally; zero network calls; `PERMIT_TERMINAL` (v5 name `PERMIT_TOMBSTONED` kept as an alias) | RT-G12-P |
| M-G11 | New permit_id while `RECONCILING` | RT-G11 | refused; `ATTEMPT_AMBIGUOUS` | RT-A8 |
| M-G12 | R1 retransmission returns the permit to `SENT` | RT-G12 | `RECONCILING`, same `episode_id`; new permit and retry refused; `ATTEMPT_AMBIGUOUS` | RT-G12-P |
| M-G13 | *(G-side; Q1)* `consumed_at` from a caller field | RT-G13a | delivery with a time field refused, `G_TIME_FIELD_REJECTED` | RT-G13a-P: delivery without a time field consumed with G-clock `consumed_at` |
| M-G14 | *(V-side)* skip `consumed_at ≥ issued_at` and log order | RT-G13b | `CONSUMED_ANOMALY(G_TIME_REGRESSION)` / `(G_TIME_IMPLAUSIBLE)`; no mapping | RT-G0 |
| M-G15 | *(G-side; Q1)* receipt re-stamped | RT-G13c | identical receipt bytes after restart and duplicate; `G_RECORD_BINDING_MISMATCH` if not | RT-G13a-P |
| M-A1 | Retry gate treats `CONSUMED_ANOMALY(CONSUMED_AFTER_EXPIRY)` as final without EFE | RT-A1 | effect `UNKNOWN`; zero permits; `REJECTED / ANOMALY_EXECUTION_UNRESOLVED` | RT-A0 |
| M-A2 | Same for `CONSUMED_UNDER_REVOKED_KEY` | RT-A2 | as RT-A1 | RT-A0 |
| M-A3 | New permit / dispatch for an anomaly attempt | RT-A3 | refused; `ATTEMPT_AMBIGUOUS` | RT-A8 |
| M-A4 | `map_attempt` maps an anomaly permit | RT-A4 | refused; `CONSUMED_ANOMALY_NOT_MAPPABLE` | RT-G0 |
| M-A5 | *(v6)* Admin review / timeout / absent receipt / `NOT_SEEN_NONFINAL` / G record / IND-0 claim accepted as EFE | RT-A5 (six cases) | refused; `ANOMALY_EXECUTION_UNRESOLVED`; zero permits | RT-A0 |
| M-A6 | *(v6)* Anomaly permit overwritten by a later `NOT_CONSUMED_FINAL` | RT-A6 | permit stays `CONSUMED_ANOMALY`; alert `G_STATUS_CONFLICT`; no replacement | RT-A6-P |
| M-A7 | *(v6)* Release / retransmit / tombstone-request of an anomaly permit | RT-A7 | refused; zero external calls; `PERMIT_TERMINAL` | RT-G12-P |
| M-A9 | *(v7)* EFE single use not enforced | RT-A9 | one `RETRY_PREPARED`; others `EFE_ALREADY_USED` | RT-A9-P |
| M-A10 | *(v7)* EFE use record and `RETRY_PREPARED` committed in separate transactions | RT-A10 | all-or-nothing after every crash | RT-A9-P |
| M-A11 | *(v7)* Issuer independence check skipped | RT-A11 | `EFE_ISSUER_NOT_INDEPENDENT` | RT-A9-P |
| M-A12 | *(v7)* More than one EFE accepted per anomaly permit | RT-A12 | one replacement; `EFE_CONFLICT` | RT-A9-P |
| M-A13 | *(v7)* `efe_enabled` ignored | RT-A13 | `EFE_DISABLED`; no state change | RT-A9-P (test manifest) |
| M-A14 | *(v8)* EFE signature/revocation evaluated under a manifest other than the one pinned at L | RT-A14 | `EFE_REVOKED` / refused | RT-A9-P |
| M-R1 | Allow R1 → R2 | RT-R1 | mode unchanged; zero external calls; `RECOVERY_MODE_CONFLICT` | RT-R0 |
| M-R2 | Allow R2 → R1 | RT-R2 | as RT-R1 | RT-R0 |
| M-R3 | Mode persisted after the first external action, or not at all | RT-R3 | same mode and `episode_id` after every restart; `RECOVERY_MODE_LOST` if unreadable | RT-R0 |
| M-R4 | `set_recovery_mode` without CAS | RT-R4 | exactly one commit; loser `STALE_VERSION`, zero external calls | RT-R0 |
| M-R5 | *(v6)* First release gated on R1 | RT-R5 | `SENT`, `tx_count = 1`, one transmission (mutant refuses) | over-strict: RT-R5 is the positive path; counterpart RT-R6 |
| M-R6 | *(v6)* Retransmission allowed in `NONE`/R2/R3 | RT-R6 (three cases) | refused; zero external calls; `RECOVERY_MODE_NOT_SET` / `RECOVERY_MODE_CONFLICT` | RT-G12-P |
| M-R7 | *(v6)* Episode opened in more than one commit | RT-R7 | never `RECONCILING` without `episode_id` and mode; `EPISODE_NOT_ATOMIC` | RT-R7-P |
| M-R8 | *(v6)* R1/R2 settable without G-SU evidence | RT-R8 | refused; `RECOVERY_MODE_DISABLED`; zero external calls | RT-R0 (enabled test manifest) |
| M-C1 | Re-initialise a missing HWM from the wall clock | RT-C1 | `CLOCK_STATE_UNAVAILABLE`; caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; diag `HWM_CURRENT_INVALID` | RT-C0 |
| M-C2 | Ignore `rollback_tol` | RT-C2: N5 reproducer | rejected; `CLOCK_ROLLBACK` | T-5.7-3 |
| M-C3 | Advance the HWM on a forward jump | RT-C3 | HWM unchanged; `CLOCK_FORWARD_JUMP` | SR-5.5 Positive |
| M-C4 | Adopt a temp without a verified exact anchor attestation | RT-C4a1, RT-C4a2, RT-C4b | per SR-5.2 named tests (a1: OK, `COMMITTED(e,s)`, `HWM_TEMP_DISCARDED`; a2, b: caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`) | RT-C4-P |
| M-C8 | Tier-A adoption ignores epoch or seq | RT-C4c-1, RT-C4c-2 | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; diag `HWM_TEMP_EPOCH_MISMATCH` / `HWM_TEMP_SEQ_MISMATCH` | RT-C4-P |
| M-C9 | Auto-select an archive | RT-C4d | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; diag `HWM_ARCHIVE_NOT_SELECTABLE` | RT-C4-P |
| M-C10 | Over-strict: reject a valid attested temp | RT-C4-P | OK, `COMMITTED(e,s+1)` (mutant: `CLOCK_STATE_UNAVAILABLE`) | over-strict: RT-C4-P is the positive path; counterpart RT-C4b |
| M-C11 | Release after S5, before S6 | RT-REL (kills at the S5 hook); also RT-C15-6 | `release_count = 0` at S5 and S6 hooks; `RELEASE_BEFORE_COMMIT` | RT-C15-8 (`release_count = 1` after S7) |
| M-C12 | Reorder commit steps | RT-C-ORD-A, RT-C-ORD-L | the tier's exact order; `COMMIT_ORDER_VIOLATION` | RT-C0 |
| M-C13 | *(v6)* Tier-A adoption ignores `prev_digest` | RT-C4e | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; diag `HWM_TEMP_PREV_DIGEST_MISMATCH` | RT-C4-P |
| M-C14 | *(v6)* Tier-A adoption ignores the ledger head | RT-C4f | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; diag `HWM_TEMP_LEDGER_HEAD_MISMATCH` (Q19 dependency) | RT-C4-P |
| M-C15 | *(v6/v7; Q20)* No commit serializer | RT-C16-1 | P1–P5 hold | RT-C16-0 |
| M-C16 | *(v7)* Base read or S0a performed before acquiring the serializer (critical section starts after S0) | RT-C16-1 with interleaving at L/S0a; RT-C16-7 | no `seq` reuse; no lost update; guard fires → fail-stop | RT-C16-0 |
| M-C17 | *(v7)* Serializer released before S6b | RT-C16-6 (crash between S6 and S6b with a queued transaction) | queued transaction never starts before S6b; LR-4 on restart | RT-S0b |
| M-C18 | *(v7)* No per-store process lock | RT-C16-3 | `V_STORE_LOCKED`; zero files | RT-C16-0 |
| M-C19 | *(v7)* Continue serving after a failure at or after S0a | RT-C16-5 | fail-stop; zero releases after the failure | RT-C16-0 |
| M-S1 | *(v7; Q19)* S0d (directory fsync) skipped | RT-S1 | referenced segment present after power-loss simulation (mutant: `LEDGER_SEGMENT_MISSING`) | RT-S0 |
| M-S2 | *(v7)* Accept an HWM that references a missing segment | RT-S2 | `CLOCK_STATE_UNAVAILABLE` / `LEDGER_SEGMENT_MISSING` | RT-S0 |
| M-S3 | *(v7)* Parse an unreferenced pending segment as authority | RT-S3 | quarantined; records not visible | RT-S0 |
| M-S4 | *(v7)* Tolerate truncated / corrupt / duplicate / ahead / tampered segments | RT-S4 (LR-3, LR-5, LR-6, LR-10, LR-13) | `CLOCK_STATE_UNAVAILABLE` with the LR code | RT-S0 |
| M-S5 | *(v7)* Finalise (LR-4) a pending segment whose digest ≠ `segment_digest_s` | RT-S5 | LR-5 | RT-S0b |
| M-S6 | *(v7)* Skip the `prev_ledger_head` chain check | RT-S6 | LR-3 | RT-S0 |
| M-S7 | *(v7)* Ignore committed segments ahead of the HWM | RT-S7 | LR-7 | RT-S0 |
| M-S8 | *(v8)* Full committed-chain check before LR-4 finalisation (v7 ordering) | RT-S8 | restart reaches serving (mutant: `CLOCK_STATE_UNAVAILABLE`) | over-strict: RT-S8 is the positive path; counterpart RT-S5 |
| M-S9 | *(v8)* Digest computed over payload including `d` or seal | RT-S9 | known-answer match | RT-S0 |
| M-S10 | *(v8)* S6a with replace semantics | RT-S10 | fail-stop; target unchanged | RT-S0 |
| M-S11 | *(v8)* Auto-create missing store directories at startup | RT-S11 | `LEDGER_STORE_LAYOUT_INVALID` | RT-S0 |
| M-S12 | *(v9)* SV-6b omitted (or run only in the LR-4 branch) | RT-S12 | fsync of both directories precedes SV-7 in every branch; segment survives the second power loss; fsync failure → no serving | RT-S8 |
| M-C5 | Release before the HWM commit | RT-C5 = T-5.7-10 with a crash between | no released decision with `H <` its time; `HWM_NOT_DURABLE` | SR-5.7 Positive |
| M-C6 | `effective_now` = raw wall clock | RT-C6 = T-5.7-1 | expired credential still rejected (mutant accepts) | T-5.7-9 |
| M-C7 | First-seen upsert | RT-C7: replay | `first_seen` unchanged; `FIRST_SEEN_IMMUTABLE` | SR-5.8 Positive |
| M-T1 | Add `max_skew` to bound (c) | RT-T1 = T-5.4-2 | rejected; `LIFETIME_EXCEEDED` | T-5.4-1 |
| M-T2 | Accept `expires_at = issued_at` | RT-T2 = T-5.4-12 | rejected; `INVALID_LIFETIME` | T-5.4-11 |
| M-P1 | IND-0 receipt drives `OBSERVED_SUCCESS` | RT-P1 | state unchanged; claim recorded; `PROVIDER_NOT_INDEPENDENT` | SR-7.3 Positive |
| M-P2 | Promotion with a provider receipt only | RT-P2 | refused; `INDEPENDENT_VERIFICATION_MISSING` | **BLOCKED (Q15)**: no promotion can succeed while Q15 is open, so no positive control exists (`TRACEABILITY_GAP` DOC-G3) |
| M-L1 | Accept a receipt with an unknown `lease_id` | RT-L1 | no state change; `UNSOLICITED_EXECUTION` | SR-2.7 Positive |
| M-L2 | Release a lease before its commit | RT-L2 | violation detected; `RELEASE_BEFORE_COMMIT` | SR-2.7 Positive |
| M-L3 | Lease timeout → `OBSERVED_FAILURE` | RT-L3 | effect `UNKNOWN`; `LEASE_NO_RECEIPT` | SR-2.7 Positive |

Close: each mutant is KILLED by its named test, in a saved log with the SR-9.4 header, **and** its positive control passes on the unmutated implementation in the same run. G-side mutants (M-G13, M-G15) need a G build (Q1). M-C14 needs Q19, M-C15 needs Q20, M-P2's positive control needs Q15. *(v7)* M-A9…M-A13 run only on test manifests (they never enable EFE in production); M-C15…M-C19 and M-S1…M-S7 need real-platform runs for Q16. **No mutant in this table has been run.**

---

## 4. OS enforcement for B1–B3 (SR-1.5)

A distinct UID is necessary and **not sufficient**. Each row is a separate claim with its own evidence.

| # | Security invariant | OS control needed (implementation-neutral) | Adversarial test (from UID_w) | Evidence to collect | Limitation of the test |
|---|---|---|---|---|---|
| 1 | W is a different principal from V and S | Distinct UIDs and primary GIDs; W is in no group of V or S; no shared supplementary group with write access | `id`; group-membership diff; try to `newgrp` / `sg` into a V group | uid/gid/groups of every process; group database excerpt | Shows identity only, not the absence of other channels |
| 2 | W cannot ptrace, inspect or signal V/S | No `CAP_SYS_PTRACE`, `CAP_KILL` or any other capability in W's effective, permitted, ambient or bounding sets; ptrace scope restricted, or a different UID with no dumpable cross-access; no `/proc/<pid>/mem` access | `ptrace attach`, read and write `/proc/<V>/mem`, `kill -STOP/-KILL`, `process_vm_writev` | capability sets of W (all 5 sets); errno per attempt | Kernel bugs are out of scope; a privileged helper could bypass this (row 8) |
| 3 | W cannot alter V/S code or dependencies | *(v5)* Every element of the **closure** is owned by non-W and not writable by W through mode bits, group membership, **POSIX ACL entries, ACL mask or default ACLs**, and the same holds for **every ancestor directory up to `/`**. The closure is: interpreter binary (and realpath), dynamic loader, `/etc/ld.so.preload`, `/etc/ld.so.cache` and `ld.so.conf*`, every shared object mapped by V/S at runtime, `sys.prefix`/`sys.exec_prefix`, every `sys.path` entry, site-packages, user site (must be disabled: `-I`/`-s` or `ENABLE_USER_SITE = False`), every `.pth` file and every path it adds or imports, `sitecustomize`/`usercustomize` search locations, `__pycache__` directories and `PYTHONPYCACHEPREFIX`, `._pth` files, zip/egg imports, the V/S package, and V/S config files | Write, create, rename, replace, chmod, setfacl, hard-link and symlink-plant on each closure path and each ancestor; plant `sitecustomize.py`, `usercustomize.py`, `.pth` and a stale `.pyc` in each import-path and cache directory. Writeability is tested by an actual attempt as UID_w, not by `access()` | (1) Runtime-derived closure: `/proc/<V>/maps`, `sys.path`, `sys.modules[*].__file__`, `site` state, captured by V at startup; (2) static closure listing; (3) the diff of (1) and (2), which must be empty or explained; (4) owner, mode, `getfacl` (access and default) for every path and ancestor; (5) errno per attempt | A path loaded lazily after startup is missed unless the runtime capture is repeated after a full test run. A missed path is a false pass. |
| 4 | W cannot change V/S launch configuration or env | The supervisor and its configuration are owned by non-W; V's env is fixed by the supervisor; no W-writable env file, wrapper or launcher | Edit the supervisor config, env files and wrapper scripts; restart V by any means available to W | config ownership listing; the env of the V process as observed by V | Proves only for the supervisor in use; another start path must be excluded by inventory |
| 5 | W cannot squat on or replace the IPC endpoint | Endpoint directory owned by UID_v and not writable by W; V verifies the endpoint it created after bind; S accepts only UID_v | Pre-create the endpoint path; replace the directory; connect to S directly | directory ownership/mode; V and S connection logs | A race at first start is covered only if the directory is pre-provisioned by non-W |
| 6 | W cannot write, rename or delete authority state | The store root, all descendants and the HWM directory (including `tmp.*`, `archive/`, the pending ledger segment) are owned by UID_v and not writable by W through mode bits, groups, **ACL entries, ACL mask or default ACLs** (default ACLs must not grant W on files created later); **every ancestor directory up to `/`** is not writable by W, or is sticky and owned by non-W, so the root cannot be renamed or replaced | Write, create, rename, unlink, hard-link and symlink-plant on every store path and every ancestor; replace the HWM; create a file in each directory and check its inherited ACL; pre-create `tmp.<e>.<s+1>` | `getfacl` (access and default) and owner/mode for every path and ancestor; the inherited ACL of a freshly created file; `fs.protected_hardlinks` / `fs.protected_symlinks` values; errno per attempt | Hard-link attacks depend on filesystem protections; test explicitly. Root and V itself are out of scope (SR-5.2(9)) |
| 7 | No shared writable volume crosses the boundary | Mount inventory: any volume writable by W contains no V/S code, config, store or endpoint | Write to every W-writable mount and check whether any V/S path changed | mount table for each domain; the intersection report | Covers only the mounts present at test time |
| 8 | No privileged helper that W can drive | Inventory of setuid/setgid binaries, file capabilities (`getcap -r`), sudo and polkit rules, D-Bus system services and their policies, socket-activated units, every Unix socket (filesystem and abstract, from `/proc/net/unix`), the container runtime sockets, cron/at spools, and remote login to V/S/root. *(v5)* For each: is it **actually reachable from UID_w** (connect, exec or call attempted as UID_w), and if reachable, can it act on V/S? Reachable + can act → row fails | For each inventory item, as UID_w: execute or connect; for sockets, `connect()` and one benign request; for D-Bus, introspect and call; `sudo -n -l`; write to cron/at spools | inventory with method and completeness review; per item: reachable (yes/no + errno), can-act (yes/no + evidence) | Inventory completeness is the weak point; review is required. Reachability is tested at test time only |

The R5b evidence does not meet this table: its runs were as root, and the non-root runs could not change ownership.

*(v5, F-07)* Row 1 (distinct UID/GID) is a precondition, not a boundary. SR-1.5 is never reported PASS on the strength of UID/GID checks, `access()` checks or mode bits alone: every row needs its own adversarial log as UID_w.

---

## 5. IPC contract (logical, transport-independent)

Envelope (canonical JSON, integer-millisecond times, no NaN/Infinity, no duplicate keys, bounded size):
```
Request  { v:1, op, request_id:hex128, idempotency_key:hex256, expected_state_version:int|null, body }
Response { v:1, request_id, status: OK|REJECTED|CONFLICT|STALE_VERSION|UNAVAILABLE|PENDING,
           reason_code, state, state_version, artifact|null, decision_receipt|null }
```
Common rules:
- The principal comes from OS attestation (SR-2.1). The binding values come from V's records (SR-2.5).
- Every mutating operation follows validate → **one atomic commit** (state + version + idempotency record + HWM [+ anchor in Tier-A] + response) → release (SR-2.8).
- A replay with the same key and digest returns the stored response, including the same artifact. A different digest gives `CONFLICT`. A stale version gives `STALE_VERSION`.

| op | Principal | Body (closed) | Precondition → transition | Durable before release | External call |
|---|---|---|---|---|---|
| `query_effect` | bound actor, admin | effect_id | read-only | — | none |
| `request_dispatch` | bound actor | effect_id, attempt_id (check only) | AUTHORIZED → DISPATCHED; lease `ISSUED → RELEASED` (SR-2.7) | lease, state, HWM, idempotency | none |
| `submit_observation` | bound actor (relay) | effect_id, attempt_id (check), raw_observation, provider_authentication | IND-1 + lease-bound → OBSERVED_*; IND-0 → `PROVIDER_CLAIM`; unknown lease → `UNSOLICITED_EXECUTION`; otherwise UNKNOWN | decision, first-seen, HWM | none |
| `submit_operation_receipt` | bound actor (relay) | effect_id, attempt_id (check), signed TRY receipt | evidence recorded (IND class noted) | evidence, first-seen, HWM | none |
| `reconcile_lease` | bound actor (trigger), V scheduler | lease_id | V queries the provider's signed lease status → RECEIPTED / NOT_EXECUTED_FINAL / stay RECONCILING | status record | provider status query (Q14) |
| `request_retry` | bound actor | effect_id, prior_attempt_id (check) | UNKNOWN → RETRY_PREPARED per SR-7.2 (a)(b)(c). Any `CONSUMED_ANOMALY` permit of the attempt → `REJECTED / ANOMALY_EXECUTION_UNRESOLVED` (no field of this body can carry EFE; DOC-G2) | state, idempotency | none |
| `request_retry_with_efe` (v7; **DISABLED**) | bound actor | effect_id, prior_attempt_id (check), EFE (SR-7.2 payload) | only if manifest `efe_enabled`: SR-7.2 atomic EFE use → `UNKNOWN → RETRY_PREPARED`; otherwise `REJECTED / EFE_DISABLED`; other refusals `EFE_ISSUER_NOT_INDEPENDENT`, `EFE_BINDING_MISMATCH`, `EFE_REVOKED`, `EFE_EXPIRED`, `EFE_ALREADY_USED`, `EFE_CONFLICT` | EFE use + replacement + state + idempotency + HWM (one commit) | none |
| `sign_permit` (IPC-2) | V only | decision_receipt, permit body without time or TTL fields | S verifies, stamps `issued_at`, TTL ≤ manifest; same permit for the same decision id | S sign-log | none |
| `set_recovery_mode` (V-internal) | V | permit_id, mode ∈ {R1, R2, R3}, expected_state_version | RECONCILING with `recovery_mode = NONE` → same state, mode set (SR-6.4); R1/R2 without evidenced G-SU → `RECOVERY_MODE_DISABLED`; mode already set → `RECOVERY_MODE_CONFLICT`; stale version → `STALE_VERSION` | `recovery_mode`, version | none |
| `release_permit` (V-internal) | V | permit_id, expected_state_version | **first release only:** ISSUED (valid, unexpired at `effective_now`) → SENT, `tx_count = 1`. No `recovery_mode` condition. Any other state → refused (SR-6.2 table) | SENT, `tx_count`, HWM, idempotency | X2: G (or relay through W) |
| `retransmit_permit` (V-internal, v6) | V | permit_id, expected_state_version | **R1 only:** RECONCILING with `recovery_mode = R1` and R1 enabled → RECONCILING, `tx_count = n+1`, same `episode_id`. `NONE` → `RECOVERY_MODE_NOT_SET`; R2/R3 → `RECOVERY_MODE_CONFLICT`; terminal → `PERMIT_TERMINAL`; all refusals with zero external calls | `tx_count`, version | X3: G (or relay through W) |
| `request_tombstone` (V-internal) | V | permit_id, expected_state_version | RECONCILING + `TOMBSTONE_REQUESTED`, only if `recovery_mode = R2`; otherwise `RECOVERY_MODE_CONFLICT`, no external call | marker | G (G-SU-5) |
| `submit_gateway_status` | bound actor (relay) or G channel | permit_id, G-signed status | SENT/RECONCILING → CONSUMED / CONSUMED_ANOMALY / NOT_CONSUMED_FINAL; SENT + non-final or unverifiable → RECONCILING (episode opened atomically: `episode_id`, mode `NONE`); RECONCILING + non-final → unchanged; terminal permit + any different status → unchanged, alert `G_STATUS_CONFLICT` | status record (+ effect transition E9/E10/E11 in the same commit) | none |
| `reconcile_permit` | bound actor (trigger), V scheduler | permit_id | V queries G; result handled as `submit_gateway_status` | as above | G status query |
| `map_attempt` (V-internal) | V | permit_id | CONSUMED → MAPPED, atomically with the effect transition to DISPATCHED(n+1); `CONSUMED_ANOMALY` → refused (`CONSUMED_ANOMALY_NOT_MAPPABLE`) | mapping | none |
| admin ops (separate channel) | admin, K_A-signed | manifest load, HWM reset / epoch, forward-jump acknowledgement, backup-restore procedure | SR-4.x, SR-5.2(10), SR-5.7(7) | audit record | none |

### 5.1 Crash points (SR-2.6, SR-2.8)

| # | Crash between | State after restart | Convergence |
|---|---|---|---|
| CP1 | validate and commit | unchanged | processed fresh |
| CP2 | commit and response | committed | the stored response is returned |
| CP3 | PREPARED commit and the S response | PREPARED | `sign_permit` retried with the same decision id; S returns the same permit |
| CP4 | S signs and `ISSUED` commit | PREPARED | as CP3. An extra signature never leaves V (no `SENT`) |
| CP5 | `ISSUED` and `SENT` commits | ISSUED (unreleased) | release resumes, or `EXPIRED` at `effective_now` |
| CP6 | `SENT` / `tx_count = n` commit and transmit | SENT (n = 1) or RECONCILING (n > 1, mode R1) | → RECONCILING (same `episode_id` if already reconciling) → query G. `CONSUMED` / `CONSUMED_ANOMALY` / `NOT_CONSUMED_FINAL` are final. `NOT_SEEN_NONFINAL` / `PENDING_NONFINAL` → SR-6.4 with the **persisted** `recovery_mode`: if `NONE`, V may commit a mode (R2 if G-SU-2/4/5 evidenced, R1 if G-SU-1…4/6 evidenced, otherwise stay NONE = hold); if already set, the same mode continues. **Never a new permit_id; never a mode switch.** |
| CP7 | transmit and G response | SENT | as CP6 |
| CP8 | G response and `CONSUMED` commit | SENT | RECONCILING; the query returns the same `CONSUMED` (G-SU-3; without G-SU-3, R3 hold) |
| CP9 | `CONSUMED` and `MAPPED` | CONSUMED | `map_attempt` retried; idempotent |
| CP10 | `TOMBSTONE_REQUESTED` commit and the G answer | RECONCILING + marker, mode R2 | repeat `request_tombstone` (G-SU-5 idempotent) or query; mode stays R2; R1 refused |
| CP11 | lease built/signed and lease commit | unchanged | nothing released; processed fresh (a new lease_id is safe because the old one was never released) |
| CP12 | lease commit and response to W | DISPATCHED, lease RELEASED-pending | the stored response returns the **same** lease |
| CP13 | W → provider sent, no receipt yet | DISPATCHED | after lease expiry: effect UNKNOWN, lease RECONCILING, signed lease-status query |
| CP14 | receipt received and decision commit | unchanged | the receipt can be re-submitted; first-seen and decision commit together |
| CP15-L | *(v7)* in L (before S0a) | unchanged | nothing written; processed fresh |
| CP15-0a | *(v7)* during S0a/S0b (segment partly written) | `current = (e,s)` | orphan pending → quarantined (LR-9); nothing released; processed fresh |
| CP15-0b | *(v7)* after S0b, before S0c | as CP15-0a | as CP15-0a |
| CP15-0c | *(v7)* after S0c, before S0d (directory entry may be lost) | as CP15-0a | as CP15-0a (segment present or absent; never referenced) |
| CP15-0d | *(v7)* after S0d, before S1 | as CP15-0a | as CP15-0a |
| CP15-1 | during or after S1 (temp partially or fully written), before S2 | as CP15-0d | temp ignored and quarantined (LR-12) after `current` validates; as CP15-0d |
| CP15-2 | after S2, before S3 | as CP15-0d | as CP15-1 (the temp name may or may not survive; never adopted) |
| CP15-3 | after S3, before S4 | as CP15-0d; temp durable | Tier-A: anchor is `(e,s)`, so the temp is unattested → quarantined (LR-12); Tier-L: never adopted → quarantined (LR-12). As CP15-0d (orphan segment quarantined, LR-9) |
| CP15-4 | *(Tier-A only)* during S4 (anchor CAS outcome unknown) | anchor `(e,s)` or `(e,s+1,d)` | V reads the anchor (authenticated): `(e,s)` → CP15-3; `(e,s+1,d)` → CP15-5; unreadable or unverifiable → `CLOCK_STATE_UNAVAILABLE` |
| CP15-5 | after S4, before S5 (Tier-A) | anchor `(e,s+1,d)`; `current = (e,s)` | adopt `tmp.<e>.<s+1>` only under SR-5.2(6) (exact digest, epoch, seq, `prev_digest`, ledger head), then S5–S6 and re-validate; otherwise `CLOCK_STATE_UNAVAILABLE` (`HWM_GENERATION_INVALID`). Outcome was not released; a client retry receives the stored response from the adopted commit |
| CP15-6 | after S5, before S6 (`release_count = 0`; RT-C15-6, RT-REL) | `current` is old or new (rename may not be durable) | Tier-A: `current` must equal the anchor; new → LR-4 path; old → CP15-5 (if the temp survived) or `CLOCK_STATE_UNAVAILABLE`. Tier-L: old → orphan segment quarantined (LR-9); new → LR-4 |
| CP15-6a | *(v7; v9)* after S6, before or during S6a | new `current`; segment in `pending/` (rename not done or not visible) | SV-6 LR-4 finalises (S6a), then SV-6b fsyncs both directories; `release_count = 0`; serving only after SV-6b succeeds |
| CP15-6b | *(v7; v9)* after S6a, before S6b | new `current`; segment visible in `committed/` (or, if the rename was not durable, in `pending/`) | SV-6 verifies it in `committed/` (LR-1) or finalises from `pending/` (LR-4); **SV-6b fsyncs both directories in either case** before SV-7; fsync failure → `CLOCK_STATE_UNAVAILABLE`; `release_count = 0` |
| CP15-7 | after S6b, before S7 (`release_count = 0`; RT-C15-7) | new `current` (committed, finalised) | committed; the stored response is returned on retry (as CP2) |
| CP15-8 | after S7 | new `current` | normal |
| CP16 | expiry-sensitive decision and its commit | unchanged | `UNAVAILABLE` was (or would have been) returned; no outcome released |
| CP17 | *(v5: merged into CP15-5; the row is kept so that references stay valid)* Tier-A anchor update and rename | anchor `(e,s+1,d)`, local `(e,s)` | exactly CP15-5: adoption only on an exact (digest, epoch, seq) match against a verified anchor read; otherwise `CLOCK_STATE_UNAVAILABLE`. Archives never; Tier-L never |
| CP18 | during backup restore | admin procedure | SR-5.2(10): new epoch, ISSUED revoked, released items reconciled, pre-epoch credentials rejected |
| CP19 | *(v5)* `set_recovery_mode` commit and the first external recovery action | RECONCILING, mode set, no action sent | the same mode is recovered; the first action is (re)sent only for that mode; any other mode → `RECOVERY_MODE_CONFLICT` |
| CP20 | *(v5)* anomaly decision (`CONSUMED_ANOMALY` commit) and response | CONSUMED_ANOMALY, effect `UNKNOWN` (one commit, E10) | no mapping; retry and new permits refused per SR-7.2(c) (DISABLED, Q18) |
| CP21 | *(v6)* non-final outcome detected after `SENT` and the episode-opening commit | SENT (no episode fields) | next `reconcile_permit` re-detects and opens the episode in one commit (`RECONCILING`, new `episode_id`, mode `NONE`); no external recovery action can precede it |
| CP22 | *(v7)* EFE transaction (`request_retry_with_efe`) at any boundary L…S7 | none or all of {EFE use, replacement record, `RETRY_PREPARED`} | before the commit point: processed fresh; after: stored response (RT-A10) |
| CP23 | *(v7)* any crash with transactions queued on the serializer | only transactions that passed their commit point | queued ones absent, unreleased; clients retry (RT-C16-6) |
| CP24 | *(v7)* during startup recovery (quarantine, LR-4 finalisation) | as before recovery | recovery re-runs from the start; it is idempotent (renames are create-exclusive; quarantined files stay quarantined) |

Duplicates and concurrency:
- Two `request_dispatch` for the same attempt → one lease (CAS).
- Two `request_retry` → one RETRY_PREPARED.
- Two `release_permit` for one `ISSUED` permit → one commit of `SENT, tx_count = 1`; the other gets the stored response (same idempotency key) or `PERMIT_ALREADY_RELEASED`; one transmission.
- Two `retransmit_permit` for the same `(permit_id, tx_count = n)` → one commit of `tx_count = n+1` (CAS on `state_version`); the loser makes no external call.
- Two `set_recovery_mode` for one permit (same or different mode) → one commit; the loser gets `STALE_VERSION` / `RECOVERY_MODE_CONFLICT` and makes no external call.
- Concurrent `submit_gateway_status` for one permit_id → one terminal outcome.
- Concurrent first presentations → one first-seen record (SR-5.8).
- Conflicting G statuses for one permit_id (`CONSUMED` vs `NOT_CONSUMED_FINAL`) → a G contract violation: the permit is frozen in `RECONCILING` and an alert is raised.
- Conflicting provider statuses for one lease → the same handling.

### 5.3 External-action register (v6, G-15)

Every action that leaves V. "Prerequisite commit" must be durable before the action (SR-2.8).

| ID | External action | Operation | Prerequisite commit | Crash points | Recovery |
|---|---|---|---|---|---|
| X1 | sign request to S (IPC-2) | `sign_permit` | `PREPARED` (with fence) | CP3, CP4 | retry with the same decision id; S returns the same permit; nothing leaves V |
| X2 | first permit transmission | `release_permit` | `SENT`, `tx_count = 1`, HWM, idempotency | CP5, CP6, CP7 | `reconcile_permit`; non-final → episode opened (CP21) |
| X3 | R1 retransmission (DISABLED, Q1) | `retransmit_permit` | mode R1 (CP19) and `tx_count = n+1` | CP6, CP19 | same mode; query; never a new permit_id |
| X4 | R2 tombstone request (DISABLED, Q1) | `request_tombstone` | mode R2 and `TOMBSTONE_REQUESTED` | CP10, CP19 | repeat (G-SU-5) or query |
| X5 | G status query | `reconcile_permit` | none (read-only at G) | CP8, CP21 | re-query; the result is committed per `submit_gateway_status` |
| X6 | lease release to W | `request_dispatch` response | lease, `DISPATCHED`, HWM, idempotency | CP11, CP12 | stored response returns the same lease |
| X7 | provider lease-status query | `reconcile_lease` | none (read-only) | CP13 | re-query |
| X8 | Tier-A anchor CAS (S4) | HWM commit | S1–S3 durable | CP15-3, CP15-4, CP15-5 | SR-5.2(6) or `CLOCK_STATE_UNAVAILABLE` |
| X9 | outcome / decision receipt to the caller (S7) | every mutating op | S6b (both tiers; commit point S6 Tier-L / S4 Tier-A) | CP2, CP15-6…CP15-7, CP16 | stored response on retry |
| X10 | alerts | various | `TRACEABILITY_GAP` DOC-G4: v1–v5 do not specify alert durability or ordering | — | — |
| X11 | EFE request or receipt | `request_retry_with_efe` (inbound only; V makes no external EFE call) | DISABLED (Q18); when enabled, prerequisite is the SR-7.2 atomic commit | CP22 | stored response |

### 5.2 X10 applicability note
X10 targeted a V-clock validity check inside the mapping (`check_pinned_permit` under `authority_now()`). The v2+
`map_attempt` reads no V clock. Its failure modes are signature (M-G1), binding (M-G2), revocation (M-G3), persistence
(M-G4) and the anomaly check (M-G8). X10 is therefore OBSOLETE / NOT APPLICABLE for the v2+ design, and is replaced by those
mutations and M-G7. On R5b code X10 remains OPEN.

---

## 6. State machines

### 6.0 Status glossary (normative for every table)

| Term | Applies to | Meaning | Final? | Asserted by |
|---|---|---|---|---|
| `ISSUED` | permit, lease | signed, durably recorded, **never released** | no | V |
| `SENT` | permit | released once (`tx_count = 1`); left on a final status or for `RECONCILING`; **never re-entered** | no (transient) | V |
| `tx_count` | permit (field) | number of committed transmissions; transport only, not an authority state | — | V |
| `episode_id` | permit (field) | identifies the reconciliation episode; set on entering `RECONCILING`, ends only at a final status | — | V |
| `recovery_mode` | permit (field) | `NONE` (hold) / `R1` / `R2` / `R3`; `NONE` committed atomically with `RECONCILING` and `episode_id`; set at most once per episode by CAS before the first external recovery action; R1/R2 only if enabled; immutable until a final status | — | V |
| `RELEASED` | lease | released to W | no | V |
| `RECONCILING` | permit, lease | released; outcome unknown; blocks a new permit or lease for the attempt | no | V |
| `TOMBSTONE_REQUESTED` | permit (marker) | an R2 request was committed or sent | no | V |
| `REVOKE_REQUESTED` | lease (marker) | revocation requested; effective only through provider checks or a final status | no | V |
| `CONSUMED` | permit | a verified G-signed `CONSUMED` was received | yes (for consumption) | G (verified by V) |
| `EFE` | evidence (v6) | execution-final evidence per the SR-7.2 contract EFE-1…8; nothing is EFE until Q18 closes | — | issuer named by Q18 |
| `CONSUMED_ANOMALY(reason)` | permit | G-signed `CONSUMED` that violates policy (`CONSUMED_AFTER_EXPIRY`, `CONSUMED_UNDER_REVOKED_KEY`, `G_TIME_IMPLAUSIBLE`, `G_TIME_REGRESSION`); lineage recorded; effect UNKNOWN; promotion blocked; never mapped. **Not evidence of non-execution**; does not satisfy SR-7.2 for retry without EFE (Q18) | yes (for consumption only; not execution-final) | G + V policy |
| `MAPPED` | permit | consumption mapped to `DISPATCHED(n+1)` | yes | V |
| `NOT_CONSUMED_FINAL` | permit (and G status) | G durably tombstoned; never consumed; never retransmitted | yes | G |
| `NOT_SEEN_NONFINAL` | G status only (never a V permit state) | G had no record at query time | no → permit stays RECONCILING | G |
| `PENDING_NONFINAL` | G status only | G is processing now | no → RECONCILING | G |
| `RECEIPTED` | lease | a verified IND-1 receipt bound to the lease | yes | provider (verified by V) |
| `NOT_EXECUTED_FINAL` | lease | the provider durably tombstoned the lease | yes | provider |
| `EXPIRED` | unreleased permit or lease; credentials consumed by V | expiry decided at `effective_now` and committed | yes | V |
| `REVOKED` | unreleased permit or lease; credentials | revocation applied before release | yes | V |
| `PROVIDER_CLAIM` | effect (annotation) | IND-0 receipt recorded; no transition | — | V |
| `CLOCK_*` | V clock | see §6.3 | — | V |

### 6.1 Effect
```
E1  AUTHORIZED ─request_dispatch (lease committed + released)─► DISPATCHED
E2  DISPATCHED ─IND-1 receipt bound to lease (verified)─► OBSERVED_SUCCESS | OBSERVED_FAILURE
E3  DISPATCHED ─IND-0 receipt─► DISPATCHED (+PROVIDER_CLAIM)
E4  DISPATCHED ─lease expired w/o receipt | invalid/unsigned/ambiguous | DUPLICATE_EXECUTION─► UNKNOWN
E5  UNKNOWN ─IND-1 verified terminal evidence─► OBSERVED_*
E6  UNKNOWN ─IND-0 receipt─► UNKNOWN (+PROVIDER_CLAIM)
E7  UNKNOWN ─SR-7.2 (a)+(b), and (c) if any permit is CONSUMED_ANOMALY─► RETRY_PREPARED     [(c) DISABLED: Q18]
E8  UNKNOWN ─request_retry with a CONSUMED_ANOMALY permit (no verified EFE)─► UNKNOWN (ANOMALY_EXECUTION_UNRESOLVED)
E9  RETRY_PREPARED ─permit CONSUMED, map_attempt (durable)─► DISPATCHED(n+1)      (Gateway executes; the permit is the authorization)
E10 RETRY_PREPARED ─permit CONSUMED_ANOMALY─► UNKNOWN                              (v6; same commit as the anomaly, CP20)
E11 RETRY_PREPARED ─permit NOT_CONSUMED_FINAL─► RETRY_PREPARED                     (v6; replacement permit allowed, §6.2 P1)
E12 OBSERVED_SUCCESS ─promotion─► requires SR-7.4 (BLOCKED: Q15; IND-0 never: Q11)
```
While a permit of the attempt is `SENT` or `RECONCILING`, the effect stays `RETRY_PREPARED` and is not advanced (SR-6.3).
Forbidden: any edge into `OBSERVED_*` without verified IND-1 evidence; any exit from `UNKNOWN` driven by time, a timeout or an assertion by W; any exit from `UNKNOWN` to `RETRY_PREPARED` or `DISPATCHED(n+1)` based on a `CONSUMED_ANOMALY` permit without verified EFE (DISABLED while Q18 is open).

### 6.2 Permit (V ledger)
```
P1  (none) ─PREPARED commit (effect RETRY_PREPARED; no other permit of the attempt SENT/RECONCILING; replacement basis (i) or (ii))─► PREPARED
P2  PREPARED ─S signs (X1), ISSUED commit─► ISSUED
P3  ISSUED ─expired at effective_now─► EXPIRED                       (unreleased only)
P4  ISSUED ─K_S revoked | epoch change─► REVOKED                     (unreleased only)
P5  ISSUED ─release_permit: commit SENT (tx_count=1), then transmit (X2)─► SENT
P6  SENT|RECONCILING ─verified G CONSUMED (SR-6.1 1–6 pass)─► CONSUMED ─map_attempt (durable)─► MAPPED
P7  SENT|RECONCILING ─verified G CONSUMED failing SR-6.1 4–6, or under revoked K_S─► CONSUMED_ANOMALY
P8  SENT|RECONCILING ─verified G NOT_CONSUMED_FINAL─► NOT_CONSUMED_FINAL
P9  SENT ─timeout | transport error | G down | unsigned/unverifiable | NOT_SEEN_NONFINAL | PENDING_NONFINAL─► RECONCILING[NONE]  (one commit: state + new episode_id + mode NONE)
P10 RECONCILING[NONE] ─set_recovery_mode(m) CAS; m=R1/R2 only if enabled─► RECONCILING[m]     (at most once per episode)
P11 RECONCILING[R2] ─commit TOMBSTONE_REQUESTED, send (X4)─► RECONCILING[R2] (+marker) ─G final─► P6 | P7 | P8
P12 RECONCILING[R1] ─retransmit_permit: commit tx_count n+1, retransmit same permit_id (X3)─► RECONCILING[R1] (same episode_id)
P13 RECONCILING[m] ─request needing a mode ≠ m, or R1/R2 disabled─► RECONCILING[m] (RECOVERY_MODE_CONFLICT | RECOVERY_MODE_NOT_SET | RECOVERY_MODE_DISABLED; zero external calls)
P14 RECONCILING ─non-final G status | no answer─► RECONCILING (hold; same episode)
P15 CONSUMED ─mapping commit failure─► CONSUMED (mapping pending; retry)
P16 CONSUMED_ANOMALY ─any later G status, any release/retransmit/tombstone/map request─► CONSUMED_ANOMALY (refused; G_STATUS_CONFLICT alert for a contradicting status)
```
There is no edge from `SENT`/`RECONCILING` to `EXPIRED` or `REVOKED`, no exit from `SENT`/`RECONCILING` without a verified G-signed final status, and no edge `RECONCILING → SENT`. `CONSUMED_ANOMALY` and `NOT_CONSUMED_FINAL` have no outgoing edge; an anomaly permit never becomes `NOT_CONSUMED_FINAL`. **Replacement permits (P1 for a later attempt) have exactly two independent bases:** (i) the prior permit is `NOT_CONSUMED_FINAL`; (ii) the prior permit is `CONSUMED_ANOMALY` and SR-7.2(c) was met with verified EFE — **DISABLED** until Q18. Unreleased `EXPIRED`/`REVOKED`: no replacement rule is defined (DOC-G1).

### 6.3 Clock and `effective_now` (V)
```
START ─SR-5.2 validation fails─► CLOCK_STATE_UNAVAILABLE ─K_A admin re-provision (new epoch, audit)─► START
START ─w0 invalid─► CLOCK_INVALID
START ─w0 < H − rollback_tol─► CLOCK_ROLLBACK
START ─w0 > H + forward_jump_max_offline─► CLOCK_FORWARD_JUMP
START ─otherwise: B = max(w0,H), L = B─► OK
OK ─each eval: c = B + (m − m0); w or m invalid─► CLOCK_INVALID ─valid re-read─► OK
OK ─w < c − drift_tol─► CLOCK_ROLLBACK ─condition clears on re-read | admin reset─► OK
OK ─w > c + drift_tol─► CLOCK_FORWARD_JUMP ─K_A admin acknowledgement (re-anchor, audit)─► OK
OK ─within tolerance─► effective_now = max(L, H, c); L = effective_now; decision + H' = max(H, effective_now) committed atomically before release
Every non-OK state: expiry-sensitive operations refused (UNAVAILABLE); no HWM commit; no outcome released.
```

### 6.4 HWM record
```
(none) ─K_A provisioning (epoch e, seq 0)─► COMMITTED(e,0)
Tier-A: COMMITTED(e,s) ─L → S0a create seg → S0b write → S0c fsync seg → S0d fsync pending/ → S1 temp → S2 fsync temp → S3 fsync dir → S4 anchor CAS (e,s)→(e,s+1,d) → S5 rename → S6 fsync dir─► COMMITTED(e,s+1) ─S6a rename seg → S6b fsync dirs─► FINALISED ─S7─► released
Tier-L: COMMITTED(e,s) ─L → S0a → S0b → S0c → S0d → S1 → S2 → S3 → S5 → S6─► COMMITTED(e,s+1) ─S6a → S6b─► FINALISED ─S7─► released   (no S4)
startup: SR-5.2(11) LR-1…LR-13 before serving; any referenced-and-broken segment ─► CLOCK_STATE_UNAVAILABLE
crash before S4 (Tier-A) / before S6 with old current (Tier-L) ─► COMMITTED(e,s)   (temp and pending segment discarded; never adopted)
crash after S4, before durable S5 (Tier-A) ─► ANCHOR_AHEAD(e,s+1,d)
ANCHOR_AHEAD ─temp exact match (digest = d, epoch = e, seq = s+1, prev_digest = d_s, ledger head = pending head [Q19]) on a verified anchor read─► S5, S6 ─► COMMITTED(e,s+1)
ANCHOR_AHEAD ─any mismatch / missing / unverifiable─► CLOCK_STATE_UNAVAILABLE
startup Tier-L: current valid & consistent ─► COMMITTED ; otherwise ─► CLOCK_STATE_UNAVAILABLE   (no temp adoption ever)
startup Tier-A: current valid & = anchor ─► COMMITTED ; anchor = current+1 ─► ANCHOR_AHEAD ; otherwise ─► CLOCK_STATE_UNAVAILABLE
CLOCK_STATE_UNAVAILABLE ─K_A reset / backup-restore procedure (SR-5.2(10))─► COMMITTED(e+1,0)
Archived generations: never selected automatically, in either tier (only via SR-5.2(10)).
```

### 6.5 Dispatch lease
```
(request_dispatch) ─sign + commit─► ISSUED ─release in the same committed response─► RELEASED
ISSUED ─expired at effective_now (unreleased)─► EXPIRED ; ISSUED ─revoked / epoch change─► REVOKED
RELEASED ─verified IND-1 receipt bound to lease─► RECEIPTED
RELEASED ─lease expired, no receipt | unverifiable─► RECONCILING
RECONCILING ─provider-signed EXECUTED + receipt─► RECEIPTED ; ─provider-signed NOT_EXECUTED_FINAL─► NOT_EXECUTED_FINAL
RECONCILING ─NOT_SEEN_NONFINAL | no answer─► RECONCILING (effect UNKNOWN; no new lease for the attempt)
RELEASED/RECONCILING ─W compromise / revocation─► same state + REVOKE_REQUESTED (non-final)
RECEIPTED ─second distinct receipt─► RECEIPTED + DUPLICATE_EXECUTION (effect UNKNOWN, alert)
```
Without provider support (Q14), `RECONCILING` can be left only by a receipt. Effects of such providers cannot reach `OBSERVED_*` until Q14 is resolved.

### 6.6 Gateway status (a requirement on G; all of it depends on Q1)
```
NO_RECORD ─valid delivery (fresh manifest, unexpired at G's trusted consumed_at, unique fence, no caller time field)─► CONSUMED (record {permit, consumed_at, g_log_seq, …} committed before execution: G-SU-1a…1d)
NO_RECORD ─G clock not OK─► NO_RECORD (PENDING_NONFINAL; nothing consumed: G-SU-1e)
NO_RECORD ─tombstone_request | delivery after expiry | stale-manifest refusal with tombstone─► TOMBSTONED
CONSUMED ─duplicate delivery | tombstone_request─► CONSUMED (same signed receipt: G-SU-3/5)
TOMBSTONED ─any delivery─► refused (G-SU-4)
Query responses: NO_RECORD → NOT_SEEN_NONFINAL; in-flight → PENDING_NONFINAL; CONSUMED → CONSUMED; TOMBSTONED → NOT_CONSUMED_FINAL
```

---

### 6.7 Transition tables (v6, G-15; normative)

Columns: precondition (beyond the trigger) · commit point (the one atomic commit that makes the transition durable; "—" = no durable state changes) · postcondition · failure behaviour (commit failure, crash or refusal). Every commit includes the idempotency record and, for expiry-sensitive transitions, the HWM per SR-5.7(4).

**Effect (§6.1)**

| ID | Precondition | Commit point | Postcondition | Failure behaviour |
|---|---|---|---|---|
| E1 | contract authorized; no ambiguous lease/permit for the attempt; clock OK | lease + `DISPATCHED` (SR-2.7(1)) | lease released (X6) | commit fails → `AUTHORIZED`, nothing released (CP11) |
| E2 | receipt IND-1, signature valid, bound to a V-issued lease of this attempt | decision + first-seen + HWM | `OBSERVED_*` | commit fails → unchanged, `UNAVAILABLE`; receipt re-submittable (CP14) |
| E3 | receipt valid but IND-0 | claim annotation | unchanged state + `PROVIDER_CLAIM` | commit fails → no annotation |
| E4 | lease expired at `effective_now` without receipt, or receipt invalid/ambiguous/duplicate | `UNKNOWN` + lease `RECONCILING` | `UNKNOWN` | commit fails → unchanged; re-evaluated |
| E5 | as E2 from `UNKNOWN` | as E2 | `OBSERVED_*` | as E2 |
| E6 | as E3 | as E3 | as E3 | as E3 |
| E7 | SR-7.2 (a)+(b), and (c) if any permit is `CONSUMED_ANOMALY` [(c) DISABLED] | `RETRY_PREPARED` | effect `RETRY_PREPARED`; P1 allowed | commit fails → `UNKNOWN`; replay returns stored response |
| E8 | a `CONSUMED_ANOMALY` permit exists; no verified EFE | — (refusal recorded) | unchanged `UNKNOWN` | always refused (`ANOMALY_EXECUTION_UNRESOLVED`) |
| E7b | *(v7; DISABLED)* `efe_enabled`; SR-7.2 (a)(b) and EFE-1…8 re-checked inside the serializer; issuer independence evidenced | one serialized commit: EFE use + replacement record + `RETRY_PREPARED` + HWM | `RETRY_PREPARED`; EFE consumed; one replacement allowed | any check fails → refusal, nothing written; failure after S0a → fail-stop; crash → CP22 |
| E9 | permit `CONSUMED` | mapping + `DISPATCHED(n+1)` (one commit) | `MAPPED` | commit fails → permit `CONSUMED`, effect `RETRY_PREPARED`; retried (CP9, P15) |
| E10 | permit `CONSUMED_ANOMALY` | anomaly + `UNKNOWN` (one commit) | `UNKNOWN` | commit fails → permit stays `SENT`/`RECONCILING`; re-query (CP20) |
| E11 | permit `NOT_CONSUMED_FINAL` | status record | `RETRY_PREPARED`; replacement allowed | commit fails → permit stays `SENT`/`RECONCILING` |
| E12 | SR-7.4 (BLOCKED, Q15) | — | — | always refused |

**Permit (§6.2)**

| ID | Precondition | Commit point | Postcondition | Failure behaviour |
|---|---|---|---|---|
| P1 | effect `RETRY_PREPARED`; no permit of the attempt `SENT`/`RECONCILING`; replacement basis (i) or (ii)[DISABLED] if a prior permit exists | `PREPARED` + fence allocation | `PREPARED` | commit fails → nothing; `UNAVAILABLE` |
| P2 | S reachable | `ISSUED` | signed permit stored, never released | S down → `PREPARED`, `SIGNER_UNAVAILABLE`; crash CP3/CP4 |
| P3 | clock OK; `effective_now > expires_at`; state `ISSUED` | `EXPIRED` + HWM | terminal | clock not OK → no transition |
| P4 | revocation manifest loaded or epoch change; state `ISSUED` | `REVOKED` | terminal | commit fails → stays `ISSUED` and is not released |
| P5 | SR-6.2 table row 1 | `SENT`, `tx_count = 1`, HWM | X2 performed after the commit | commit fails → `ISSUED`, no transmission; transmit fails → P9 later (CP5–CP7) |
| P6 | SR-6.1 items 1–6 pass | status record | `CONSUMED`; then E9 | commit fails → unchanged; re-query returns the same receipt (CP8) |
| P7 | SR-6.1 items 1–3 pass, 4/5/6 fail, or SR-4.7(a2) | anomaly + E10 (one commit) | terminal | commit fails → unchanged (CP20) |
| P8 | verified `NOT_CONSUMED_FINAL` | status record + E11 | terminal | commit fails → unchanged |
| P9 | non-final outcome after `SENT` | `RECONCILING` + `episode_id` + mode `NONE` (one commit) | episode open | commit fails / crash → `SENT`; re-detected (CP21) |
| P10 | mode `NONE`; R1/R2 enabled if requested; version matches | `recovery_mode` | mode fixed for the episode | conflict/disabled/stale → refused, zero external calls |
| P11 | mode R2 (enabled) | `TOMBSTONE_REQUESTED` | X4 sent | crash CP10 → repeat or query |
| P12 | mode R1 (enabled) | `tx_count = n+1` | X3 sent; state unchanged | crash CP6/CP19 → same mode; query |
| P13 | — | — (refusal recorded) | unchanged | zero external calls |
| P14 | — | — | unchanged | — |
| P15 | mapping commit failed | — | `CONSUMED`, mapping pending | retried (CP9) |
| P16 | permit `CONSUMED_ANOMALY` | alert record only | unchanged | refusals with zero external calls |

**Clock (§6.3)** — clock states are in V's memory; the only durable writes are HWM commits (§6.4).

| ID | Transition | Precondition | Commit point | Postcondition | Failure behaviour |
|---|---|---|---|---|---|
| K1 | START → `CLOCK_STATE_UNAVAILABLE` | SR-5.2 validation fails | — | expiry-sensitive ops refused | — |
| K2 | START → `CLOCK_INVALID` / `CLOCK_ROLLBACK` / `CLOCK_FORWARD_JUMP` | SR-5.7(1) | — | as left | — |
| K3 | START → OK | SR-5.7(1) otherwise | — | `B`, `L` set | — |
| K4 | OK → fault state | SR-5.7(2) | — | no HWM commit, no release | — |
| K5 | fault → OK | SR-5.7(7) (re-read; admin reset / acknowledgement K_A-signed) | admin audit record where SR-5.7(7) requires one | OK | admin record fails → stays in fault |
| K6 | OK evaluation | within tolerance | the caller's decision commit (HWM included) | `effective_now` used | commit fails → `UNAVAILABLE`, nothing released |
| K7 | `CLOCK_STATE_UNAVAILABLE` → START | K_A re-provision / SR-5.2(10) | new epoch record | `COMMITTED(e+1,0)` | fails → stays unavailable |

**HWM (§6.4)**

| ID | Transition | Precondition | Commit point | Postcondition | Failure behaviour |
|---|---|---|---|---|---|
| H1 | (none) → `COMMITTED(e,0)` | K_A provisioning | provisioning record | committed | — | *(v8: provisioning also creates `ledger/`, `pending/`, `committed/`, `quarantine/` and the HWM directory, mode 0700, owner UID_v, with parent fsync; LR-14)*
| H2 | `COMMITTED(e,s)` → `COMMITTED(e,s+1)` → finalised | serializer held (SR-5.2(12)); base read inside it | Tier-A S4; Tier-L S6; finalised at S6b | S7 allowed after S6b | refusal before S0a: clean abort; failure at/after S0a: fail-stop; crash: CP15-L…CP15-8, LR table |
| H7 | startup ledger check → OK | SR-5.2(11) LR-1 (after LR-4/LR-8 completion where applicable) | LR-4 / LR-8 finalisation renames + fsync | serving may start | — | *(v8: in the order SV-1…SV-9)* *(v9: SV-6b directory fsync is part of the H7 precondition; its failure is H8)*
| H8 | startup ledger check → `CLOCK_STATE_UNAVAILABLE` | LR-2, 3, 5, 6, 7, 10, 11, 13 | — | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE` | K_A procedure only (H6) |
| H3 | startup → `COMMITTED` | Tier-L: `current` valid; Tier-A: `current` valid and = anchor | — | OK | otherwise H4 / H5 |
| H4 | startup → `ANCHOR_AHEAD` → `COMMITTED(e,s+1)` | Tier-A; SR-5.2(6) exact match | S5 + S6 during recovery | `HWM_TEMP_ADOPTED` | any mismatch → H5 |
| H5 | startup → `CLOCK_STATE_UNAVAILABLE` | any SR-5.2(5)/(6) failure | — | caller `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE` | — |
| H6 | `CLOCK_STATE_UNAVAILABLE` → `COMMITTED(e+1,0)` | K_A reset / restore (SR-5.2(10)) | new epoch record | archives only via this path | fails → stays unavailable |

**Lease (§6.5)**

| ID | Transition | Precondition | Commit point | Postcondition | Failure behaviour |
|---|---|---|---|---|---|
| L1 | → `ISSUED` → `RELEASED` | E1 preconditions | lease + E1 (one commit) | X6 | CP11/CP12 |
| L2 | `ISSUED` → `EXPIRED` / `REVOKED` | unreleased; expiry at `effective_now` / revocation | state record (+HWM) | terminal | stays `ISSUED`, never released |
| L3 | `RELEASED` → `RECEIPTED` | IND-1 receipt bound to the lease | decision + first-seen | E2 | CP14 |
| L4 | `RELEASED` → `RECONCILING` | expired without receipt / unverifiable | state + E4 | X7 queries | unchanged; re-evaluated |
| L5 | `RECONCILING` → `RECEIPTED` / `NOT_EXECUTED_FINAL` | provider-signed final status (Q14) | status record | terminal | unchanged; re-query |
| L6 | `RECONCILING` → `RECONCILING` | non-final / no answer | — | hold | — |
| L7 | `RELEASED`/`RECONCILING` + `REVOKE_REQUESTED` | W compromise / revocation | marker | non-final | marker commit fails → retried |
| L8 | `RECEIPTED` + `DUPLICATE_EXECUTION` | second distinct receipt | alert + E4-style `UNKNOWN` | effect `UNKNOWN` | unchanged until committed |

**Gateway (§6.6; requirements on G, all Q1)**

| ID | Transition | Precondition | Commit point (at G) | Postcondition | Failure behaviour |
|---|---|---|---|---|---|
| G1 | `NO_RECORD` → `CONSUMED` | fresh manifest; G clock OK; unexpired at G's `consumed_at`; unique fence; no caller time field | consumption record (G-SU-1c) before execution | signed receipt bound to the record | crash before commit → `NO_RECORD`; after → `CONSUMED` (G-SU-3) |
| G2 | `NO_RECORD` → `NO_RECORD` | G clock not OK | — | `PENDING_NONFINAL` | — |
| G3 | `NO_RECORD` → `TOMBSTONED` | tombstone request / late delivery / stale-manifest refusal with tombstone | tombstone record | refuses forever (G-SU-4) | crash before commit → `NO_RECORD` |
| G4 | `CONSUMED` → `CONSUMED` | duplicate / tombstone request | — | original receipt (G-SU-3/5) | — |
| G5 | `TOMBSTONED` → refuse | any delivery | — | refused | — |

## 7. Implementation plan and dependency ordering

P0 items reduce risk on the current code. They do **not** lift BLOCKED.

| ID | Item | Addresses | Depends on | Exit evidence (each with SR-9.4 header) |
|---|---|---|---|---|
| P0-a | RT-X06-1…4 + mutation run | X06 | — | X06 KILLED by RT-X06-2 (saved log). **Not produced.** |
| P0-b | RT-X10-legacy + mutation run on current code | X10 (R5b) | — | X10 KILLED on R5b code (saved log). **Not produced.** v2+ status stays OBSOLETE |
| P0-c | Remove caller/env secrets | N9, N10 | Q7 | reproducers fail |
| P0-d | Key-file custody | N11 | — | 3 sub-cases refused |
| P0-e | SR-3.4 key table incl. `custody_domain` | Pi-A4b, KO-5 | — | table + scan |
| P1-a | OS boundary per §4 | SR-1.5 | Q8b | §4 rows 1–8 |
| P1-b | V daemon, IPC-1, V sole writer | N1/N2/N3/N8 | P1-a | SR-1.1, 1.3, 2.1–2.6, 2.8 |
| P1-c | No in-process path in the client | SR-1.4 | P1-b | scan + refusal |
| P1-d | S + IPC-2; Ed25519 migration | Pi-A4b | P1-a, P1-b, P0-e | key matrix refused |
| P1-e | Dispatch lease, V side (SR-2.7 items 1–3, 5–9) | DT-5 | P1-b | lease tests vs V |
| P2-a | HWM single-generation commit (tier-specific S0–S7), `effective_now`, first-seen (SR-5.2, 5.7, 5.8) | N5, DT-1/2/6/11 | P1-b, Q5, Q16, Q17, **Q19, Q20** | T-5.7-*, SR-5.2 / 5.8 tests, RT-C0, RT-C4-P…RT-C4f, RT-C15-0…8, RT-REL, RT-C-ORD-A/L, RT-C16-0…3, M-C1…C15 |
| P2-a2 | Tier-A anchor (SR-5.6) **or** signed Tier-L risk acceptance | DT-1 | P2-a, Q12 | Tier-A tests, or the signed acceptance |
| P2-b | TTL checks (a)–(f) | N4, N4c, DT-7 | P1-b, Q6 | T-5.4-1…13 |
| P2-c | Permit state machine, persist-before-release, R3 hold, `release_permit`/`retransmit_permit` split, `tx_count`/`episode_id`/`recovery_mode`, anomaly handling (retry DISABLED) | N6 (V side), DT-8, DT-9 | P1-b, P1-d | CP1–CP10, CP19–CP21, RT-G4/5/6/9/10/11/12, RT-R0…R8, RT-A0…A8 |
| P2-d | Gateway contract G-SU-1…6, signed statuses, manifest, TTL at G | N6, DT-3 | **Q1** | per-G-SU evidence |
| P2-e | Mapping per SR-6.1 (incl. items 5–6); retire RT-X10-legacy | N6, X10, DT-10 | P2-c, P2-d | RT-G1/2/3/7/8/8-P/13b |
| P2-f | Enable SR-6.4 R2 and/or R1 | DT-3 | P2-d | SR-6.4 tests against a G build |
| P2-g | Provider lease support, signed lease status, IND classification | DT-4, DT-5 | **Q14, Q11**, P1-e | SR-2.7 item-4 tests, SR-7.3 tests |
| P3-a | Manifest, rollback, rotation, revocation | SR-4.x | P1-b, P2-d, Q9 | drills |
| P3-b | CI split, pinned artifacts, digests | SR-9.x | P1-b, P1-d | adversarial commit, secret dump |
| P3-c | Independent promotion verifier | SR-7.4, N10 | **Q15**, Q7 | promotion tests |
| P4 | SR-8.1, SR-10.1, full SR-M.3 mutation run on an independent runner | gate | all | logs |

Ordering:
1. P0 (all items in parallel).
2. P1-a → P1-b → {P1-c, P1-d, P1-e}.
3. {P2-a → P2-a2, P2-b, P2-c}.
4. P2-d (blocked by Q1) → {P2-e, P2-f}.
5. P2-g (blocked by Q14 and Q11).
6. P3-a → P3-b → P3-c (blocked by Q15).
7. P4.

---

## 8. Implementation options (non-normative; none of them is assumed to be available)

- Separation: distinct OS users; user-namespaced containers; microVMs; separate hosts; separate CI jobs or runners.
- IPC: Unix-domain socket with kernel peer credentials; ACL'd named pipe; vsock; loopback mTLS with per-principal certificates.
- Key custody: owner-only file opened without following links and checked by fstat on the handle; OS keychain; TPM; HSM; KMS; hardware token.
- Time: OS clock plus a sealed, persisted HWM (minimum); authenticated time (NTS / Roughtime-style); a hardware monotonic counter (Q12).
- Anchors: a K_A-signed manifest in a repository; TUF-style metadata; threshold root signatures.
- Supervision: any supervisor that W cannot control. systemd, root and any particular CI are not assumed.

---

## 9. Gate to lift BLOCKED

All of the following, logged on an **independent runner**, **non-root with two or more distinct UIDs**, each log with the SR-9.4 header:
1. Every §4 row is met (SR-1.5), and SR-1.1, 1.2 and 1.3 are closed.
2. The N1, N2, N3, N5, N8, N9, N10, N11 and Pi-A4b reproducers fail against isolated V and S.
3. N4, N4c and N6 are resolved per SR-5.4 and SR-6.1, including at G, or risk-accepted by a named owner with stated bounds.
4. X06 is KILLED (SR-M.1). X10 is dispositioned per SR-M.2. Every SR-M.3 mutant is KILLED. All of these require saved mutation results.
5. SR-3.4 has zero violations of KO-1 to KO-5.
6. SR-8.1, SR-10.1 and SR-2.8 logs are complete.
7. **HWM tier decided and evidenced:** Tier-A tests pass on a real mechanism, or a signed Tier-L risk acceptance names the store-rollback residual and R-CLK-1 (SR-5.6, SR-5.7).
8. **CP6 finality:** SR-6.4 R3 tests pass. R1 or R2 may be enabled only with saved G-SU evidence.
9. **Independence and promotion:** SR-7.3 tests pass. Promotion stays disabled until SR-7.4(ii) is specified and evidenced. W = provider (IND-0) effects stay BLOCKED from `OBSERVED_SUCCESS`.
10. **Every BLOCKER in §11 has a recorded decision with evidence:** Q1, Q5, Q6, Q7, Q8b, Q9, **Q11**, **Q12**, Q14, Q15, Q16, Q17, **Q18**, **Q19**, **Q20**.
11. **Anomaly retry (v5; v6 G-05).** RT-A0…A8 pass and M-A1…A7 are KILLED. **Full lift** of anomaly retry/replacement requires Q18 closed with EFE-1…EFE-8 specified and evidenced, plus new tests for the EFE path; until then the function is DISABLED.
12. **Recovery mode and HWM steps (v5; v6).** RT-R0…R8, RT-G12, RT-C0, RT-C4-P, RT-C4a1…RT-C4f, RT-C15-0…8, RT-REL and RT-C-ORD-A/L pass, and M-R1…R8, M-G12, M-C4, M-C8…C15 are KILLED. RT-C4f/M-C14 additionally need Q19; RT-C16-*/M-C15 need Q20. *(v7)* Also RT-C16-0…8, RT-S0…S7, RT-A9-P…RT-A13 pass and M-C15…M-C19, M-S1…M-S7, M-A9…M-A13 are KILLED, on real target platforms (Q8b, Q16) for the C/S families.
13. **Scoped lift (v6).** A lift that does not satisfy every item above requires a signed scope statement that lists (a) every function enabled, (b) every function still locked, and (c) the BLOCKERs that keep each locked function locked. While Q18 is open, (b) must include anomaly retry and anomaly replacement; while Q1 is open, R1 and R2; while Q15 is open, promotion; while Q14/Q11 are open, `OBSERVED_*` for the affected providers. *(v8)* `efe_enabled` cannot be set by any scoped lift while EFE-8 post-commit handling or R-EFE-RES is open. A scoped lift may not enable any of these indirectly (for example by treating an admin decision as EFE, or by enabling R1/R2 on a G test double).

Until then: **BLOCKED.** Items 7–10 can only narrow the scope of a future lift. For example, "lift for effects without promotion and without Gateway R1/R2" requires an explicit, signed scope statement.

---

## 10. Status summary

Every SR in §3 is **DESIGN / NOT VERIFIED**. No finding in §1 is closed by this document. The statuses in §1 are unchanged
from the R5b review evidence. DT-1…DT-7 are design threats with no reproduction. Overall: **BLOCKED / DESIGN ONLY / NOT VERIFIED.**

---

## 11. Unresolved design questions

| Q | Question | Status | Decision, or what is needed | Blocks |
|---|---|---|---|---|
| Q1 | Does G implement signed statuses, G-SU-1…6, manifest consumption with a version binding, the TTL checks, and fence enforcement? Through which manifest channel? | **BLOCKER** | Evidence from a G build. Nothing is assumed. Until then: R3 hold only; no Gateway-side closure | SR-4.6, SR-6.4 R1/R2, SR-7.1, P2-d–f, gate 3, 8, 10 |
| Q2 | Timestamp resolution ε | RESOLVED BY DECISION | Integer milliseconds since the Unix epoch, UTC; ε = 1 ms. Migration from float seconds required | SR-5.4 |
| Q3 | Consumption under a revoked K_S | RESOLVED BY DECISION (v5 clarified) | `CONSUMED_ANOMALY(CONSUMED_UNDER_REVOKED_KEY)`: lineage recorded, effect UNKNOWN, promotion blocked, admin review, no mapping. *(v5)* Not evidence of non-execution: retry and new permits for the attempt stay refused unless SR-7.2(c) is met (Q18). Admin review is not EFE. The reviewer identity depends on Q9 | SR-4.7, SR-7.2(c) |
| Q4 | Attempt and fence after `NOT_CONSUMED_FINAL` | RESOLVED BY DECISION (V side); G side is part of Q1 | New permit_id; fence strictly greater than any fence used before for the effect. A new permit only after a final status | SR-6.4, SR-7.1 |
| Q5 | `rollback_tol`, `drift_tol`, `forward_jump_max_offline` values, and the procedure after a long outage | **BLOCKER** | Values per platform; R-CLK-1 is sized by `rollback_tol` | SR-5.5, SR-5.7, gate 7 |
| Q6 | `max_ttl[purpose]`, `max_skew` | **BLOCKER** | Policy values, including `dispatch-lease` | SR-5.4, SR-2.7 |
| Q7 | Principal that issues evidence (N10) and contract (N9) attestations | **BLOCKER** | Draft: K_V decision for contract attestations; evidence attestations undecided | P0-c, SR-3.4, SR-7.4 |
| Q8a | Is co-locating V and S acceptable? | RESOLVED BY DECISION | **Not acceptable** for the gate; development use only | SR-1.2 |
| Q8b | Target platforms where §4 must hold | **BLOCKER** | List the platforms (developer host, CI runner, production) | P1-a |
| Q9 | Admin domain identity, K_A custody, threshold, reset workflow | **BLOCKER** | — | SR-4.5, SR-5.2(10), Q3 reviewer |
| Q10 | V transmits to G directly, or W relays | RESOLVED BY DECISION | Both are allowed: G statuses are signed and release-after-commit holds. The choice affects only denial of service | §5 |
| Q11 | Trust when W and the provider are the same principal | **BLOCKER (mandatory)** | Normative part decided (SR-7.3: IND-0 is a claim only). Still needed: which providers are IND-1 in the target deployments (for example MiniMind), with §4 evidence for their custody domain | SR-7.2–7.4, gate 9, 10 |
| Q12 | Non-rollbackable anchor for the HWM, ledger and first-seen | **BLOCKER** | Two-tier decision (SR-5.6). Still needed: a Tier-A mechanism on the platform, or a signed Tier-L risk acceptance | SR-5.2, SR-5.6, gate 7 |
| Q13 | G-signed `consumed_at > expires_at` | RESOLVED BY DECISION (v5 clarified) | `CONSUMED_ANOMALY(CONSUMED_AFTER_EXPIRY)`. *(v5)* No mapping; retry and new permits refused unless SR-7.2(c) is met (Q18). Same handling for `G_TIME_IMPLAUSIBLE` and `G_TIME_REGRESSION` | SR-6.1, SR-7.2(c) |
| Q14 | Can providers verify leases, enforce single use, check revocation, and give signed lease status? | **BLOCKER (new)** | Per-provider evidence. Without it, that provider's effects never reach `OBSERVED_*` | SR-2.7, P2-g |
| Q15 | Independent verification mechanism for promotion | **BLOCKER (new)** | Specify a verifier principal or deterministic V checks; out of R5c scope | SR-7.4, gate 9 |
| Q16 | Atomic rename and fsync durability semantics on the target filesystems | **BLOCKER (new)** | Platform evidence, or an alternative commit primitive | SR-5.2(2) |
| Q17 | Monotonic clock behaviour across suspend and VM migration | **BLOCKER (new)** | Platform evidence; the default fails closed | SR-5.7(9) |
| Q18 | *(v5; v6 contract; v7 design)* EFE after `CONSUMED_ANOMALY` | **BLOCKER** | v7 specifies EFE-1…8 requirements, the trust boundary and the atomic use transaction (SR-7.2, `request_retry_with_efe`, CP22). Still needed: the issuer's identity, key and custody domain; §4 independence evidence against every excluded domain; resource support for journal checkpoints and refusal records (EFE-5/6); post-commit conflict handling (EFE-8, part); implementation evidence and independent review. Until then `efe_enabled = false`: anomaly retry and replacement DISABLED | SR-7.2(c), DT-8, gate 10, 11, 13 | *(v8: also needed — EFE-8 post-commit protocol (BLOCKED); an independent mechanism for R-EFE-RES or a signed acceptance; manifest binding now specified, EFE-7)*
| Q19 | *(v6; v7 design)* Pending ledger segment (S0) format and recovery | **BLOCKER** | v7 specifies naming, ownership, encoding, digest, head chain, S0a–S0d, S6a–S6b and recovery LR-1…LR-13 (SR-5.2(2)(11)). Still needed: platform evidence that create-exclusive, rename and directory fsync give the assumed durability (Q16); RT-S*/RT-C15-* evidence; independent review | SR-5.2, gate 10, 12 | *(v8: startup ordering SV-1…SV-9, non-recursive digest, no-replace rename primitive and directory provisioning specified; platform evidence for `RENAME_NOREPLACE`-equivalent and directory fsync still needed, Q16)* *(v9: SV-6b closes the CP15-6a/6b durability gap in the document; still needs Q16 platform evidence and RT-S12 on a crash-consistency harness)*
| Q20 | *(v6; v7 design)* Serialization of commits within V and across processes | **BLOCKER** | v7 specifies the serializer (L…S6b), the per-store lock, ownership, fail-stop and guards (SR-5.2(12)). Still needed: platform lock semantics (Q8b, Q16); RT-C16-0…8 evidence with real concurrency; independent review | SR-5.2, gate 10, 12 |

### 11.1 Decision-request sheet (v4, E-05)

Every row stays **BLOCKER**. A "Draft default" is a proposal for the owner to accept, change or reject; it is **DRAFT / NOT ADOPTED** and must not be implemented or cited as a decision until a named owner signs it. "—" means no default is reasonable without the owner.

Dependency order: **Q8b first** (it fixes the platforms that Q5, Q12, Q16 and Q17 are about), then **Q9** (it names who signs every other decision), then the rest.

| Q | Owner input needed (exact) | Evidence that closes it | Draft default (DRAFT / NOT ADOPTED) |
|---|---|---|---|
| Q8b | List of target platforms: OS, kernel, filesystem, container or VM runtime, for developer host, CI runner, production | Signed platform list | Gate scope = CI runner + production only; developer host is development use (consistent with Q8a) |
| Q9 | Admin-domain identity; K_A custody (HSM, offline key, or threshold); threshold m-of-n; reset workflow; the Q3 reviewer | Signed custody statement; SR-4.5 drill log | Offline K_A, 2-of-3 threshold, reviewer ≠ W operator |
| Q1 | For a named G build: which of signed statuses, G-SU-1…6, manifest consumption with version binding, G-side TTL checks and fence enforcement it implements; the manifest channel | Per-item SR-4.6 test logs against that G build | — (nothing about G is assumed; R3 hold remains) |
| Q5 | `rollback_tol`, `drift_tol`, `forward_jump_max_offline` per Q8b platform; post-outage procedure | Signed policy values in the manifest; T-5.7 logs at those values | `rollback_tol` = 2 000 ms; `drift_tol` = 1 000 ms; `forward_jump_max_offline` = 0 (any offline forward jump requires admin re-attestation). R-CLK-1 is then ≤ 2 000 ms |
| Q6 | `max_ttl[purpose]` for permit, lease, dispatch-lease, TRY receipt, decision receipt; `max_skew` | Signed manifest `policy`; T-5.4 logs at those values | `max_skew` = 2 000 ms; `max_ttl`: permit 300 000 ms (matches the T+299/T+301 vectors in RT-G7), dispatch-lease 300 000 ms, TRY receipt = current `_MAX_TTL` (to be read from code, not assumed), decision receipt 60 000 ms. Issuers then issue TTL ≤ `max_ttl − max_skew` (SR-5.4) |
| Q7 | Principal that issues contract attestations (N9) and evidence attestations (N10) | Updated §2.2 row and SR-3.4 table | Contract: K_V decision (as already drafted). Evidence: none until Q15; N10 paths stay refused |
| Q11 | For each provider in the target deployment (for example MiniMind): its custody domain, and whether it is separate from W | `custody_domain` manifest entries + §4 evidence for each IND-1 domain | All providers IND-0 until evidenced (this is already the SR-7.3 rule; the default only makes it explicit) |
| Q12 | Tier-A mechanism on each Q8b platform (TPM NV counter, remote append-only log, or other), or a signed Tier-L risk acceptance | Tier-A tests on the real mechanism, or the signed acceptance naming the store-rollback residual and R-CLK-1 | — (choice depends on Q8b hardware) |
| Q14 | Per provider: lease verification, single use, revocation check, signed lease status | Per-provider SR-2.7 test logs | Providers without evidence: effects never reach `OBSERVED_*` (already the rule) |
| Q15 | Independent-verification mechanism for promotion: deterministic V checks on digest-referenced artifacts, or a named verifier principal with its own key | A spec revision defining SR-7.4(ii), then its tests | Out of R5c scope; promotion stays BLOCKED |
| Q16 | Filesystem and mount options on each Q8b platform; whether `rename` + `fsync(file)` + `fsync(dir)` is durable there | Power-loss / crash test logs on each platform, or a chosen alternative primitive | — (platform evidence only) |
| Q17 | Monotonic-clock source and behaviour across suspend and VM live migration on each Q8b platform | Suspend/migration test logs | Treat suspend or migration as `CLOCK_STATE_UNAVAILABLE` until evidenced (fail closed; already the SR-5.7(9) default) |
| Q18 | Issuer identity/key/custody for the v7 EFE design, its §4 independence evidence, resource journal and refusal support | EFE key in the manifest with `custody_domain` + §4 evidence, a spec revision covering EFE-1…8 and DOC-G2, and tests | — (no default: anomaly retry stays DISABLED) |
| Q19 | Platform durability evidence for the v7 S0/S6a design | Q16 evidence + RT-S0…S7 + RT-C15-* | — (no default; v6 invents no semantics) |
| Q20 | Platform lock semantics and concurrency evidence for the v7 serializer | RT-C16-0…8 + M-C15…M-C19 | — |

Values in Q5 and Q6 are starting points for review only. They have not been tested, and no test in this repository uses them.

---

## 12. Evidence not yet produced

From the R5b / review2 evidence README (inherited):
- X01–X11 extra-mutant outputs were **not saved**. "X06, X10 survived" and "X01/X03/X04/X11 killed only by the full suite" were **reported in chat only**.
- The FIFO/O_NONBLOCK isolation run (fifo-only rc=124; 112 passed) was not saved.
- The review copy's full-suite run (991 passed) appears only inside the unsaved extra_full output.
- The review2 collection reconciliation was not saved (only the lists bc/pc).
- The review2 logs r1/r2/r3 have no embedded header (date, command, source and test hashes).
- Runs were by one agent session, mostly as root, in one container, unsigned. The SHA256 sums prove integrity only after hashing.
- Non-root runs: one environmental failure (`sudo -n chown`). Root-only tests were skipped under uid 65534.
- Real Gateway CLI tests were skipped (`HARNESS_GATEWAY_CLI` not set), so behaviour is UNKNOWN. Gateway-side expiry is UNKNOWN.
- No anchors deployed under `/etc/aios`. CI workflows not run, so CI behaviour is UNKNOWN.
- `11_key_classification.md` is stale: it predates N9, N10 and N11.

For this specification: **none of the SR tests, §4 rows, crash points, mutation runs or drills has been executed.**
No implementation exists.

For v3 specifically: no new evidence was produced. None of the following has been executed:
- the HWM, `effective_now`, first-seen, lease, Gateway-finality or independence tests;
- any mutation run, including X06 and X10;
- any §4 row.

No Gateway or provider operation was performed.

For v9: no new evidence was produced; no test or mutation was run.

For v8: no new evidence was produced; no test or mutation was run.

For v7: no new evidence was produced. No test or mutation was run. Executed: `sha256sum`, `stat`, `diff` and the edit/check scripts on documents only.

For v6: no new evidence was produced. No test, mutation, §4 row, crash drill, Gateway or provider operation was executed. The only executions were `sha256sum`/`stat` and the document-check script recorded in `R5c_v6_AUDIT_REPORT.md`.

For v5: no new evidence was produced. No test, mutation, §4 row, crash drill, Gateway or provider operation was executed. The only executions were the document checks in §13.2 and `sha256sum` of v1–v5.

For v4: no new evidence was produced and nothing was executed except the document checks in §13.1 (a template-completeness script over this file, and `sha256sum -c` of v1–v3).

---

## 13. Self-audit (v3)

| # | Check | Method | Result |
|---|---|---|---|
| P0-1 | No automatic fallback to an older HWM generation. Older generation only with anchor proof. Torn, missing, corrupt, gap and restore cases specified. B3 scope stated. No claim that a seal prevents replay | SR-5.2(3)(5)(6)(9)(10), SR-5.6, §6.4, CP15/CP17/CP18, M-C4 | Satisfied in text. Q12 remains a BLOCKER |
| P0-2 | One `effective_now`, never below `H`. Wall and monotonic readings combined. Restart, in-tolerance rollback, invalid readings and forward jump defined. HWM committed with each decision before release. Boundary tests | SR-5.7 rules 1–9, T-5.7-1…10, §6.3 | Satisfied. Bounded residual R-CLK-1 stated, not hidden |
| P0-3 | `NOT_SEEN_NONFINAL` vs `NOT_CONSUMED_FINAL`. Retransmission only under evidenced G-SU. Tombstoned never retransmitted. No new permit while ambiguous. Crash, delay, duplicate, concurrency and tombstone tests | SR-4.6(5)(6), SR-6.3, SR-6.4, CP6/CP10, §6.2, §6.6 | Satisfied. R1 and R2 disabled pending Q1 |
| P0-4 | An IND-0 receipt never drives `OBSERVED_SUCCESS` or promotion. Independent evidence defined. Q11 is a mandatory blocker | SR-7.2–7.4, §6.1, §9 items 9–10 | Satisfied. Promotion BLOCKED (Q15) |
| P1-5 | Lease binds effect, contract, provider, attempt, fence, policy and expiry. Signature, replay, idempotency, terminal states, unsolicited and duplicate detection, revocation, timeout, no fallback | SR-2.7 items 1–11, §5, §6.5, CP11–CP13 | Satisfied in text. Provider capability is Q14 |
| A-1 | Positive lifetime required; zero and negative TTL rejected | SR-5.4(f), T-5.4-11…13, M-T2 | Satisfied |
| A-2 | First-seen atomic; not resettable by replay, collision, concurrency or GC | SR-5.8, M-C7 | Satisfied |
| A-3 | Unambiguous status semantics | §6.0 glossary; terms checked in §3 and §5–§6 and in the Area 10 table | Satisfied. `NOT_SEEN_NONFINAL` and `PENDING_NONFINAL` appear only as G statuses. `EXPIRED` and `REVOKED` appear only for unreleased items or V-consumed credentials |
| A-4 | No crash point releases an artifact before its durable state | §5.1 CP1–CP18 and SR-2.8 | Satisfied |
| A-5 | No success response before the state and idempotency record are durable | SR-2.6, SR-2.8, SR-5.7(4), §5 common rules | Satisfied |
| A-6 | Every Q is resolved or an explicit BLOCKER; no invented capability | §11 | 6 resolved by decision (Q2, Q3, Q4-V, Q8a, Q10, Q13); 12 BLOCKERs |
| A-7 | §9 gate includes every security-relevant BLOCKER, including Q11, HWM and CP6 | §9 items 7–10 | Satisfied |
| A-8 | *(v4 note: inaccurate for SR-7.2–7.4, see §13.1 V4-2)* Every new or changed invariant has positive and adversarial tests, evidence and an objective close criterion | Script check of every SR block for Positive / Adversarial (or Tests) / Evidence / Close: SR-2.7, 2.8, 4.6, 5.2, 5.3, 5.5–5.8, 6.1–6.4, 7.1–7.4 | Satisfied for all new or changed SRs (the first script run found gaps in 5.3, 5.5, 5.6, 6.1–6.3, 7.1 and 7.2; these were fixed and the script re-run). **Known gap, inherited unchanged from v2:** SR-2.1–2.6, 3.1–3.4, 4.1–4.5, 4.7, 5.1, 8.1, 9.1–9.4, 10.1 and M.1–M.3 do not all carry explicit Positive and/or Evidence lines. Each has a Close criterion. Not changed in v3 (no weakening); a follow-up revision should complete them |
| A-9 | X06 and X10 honesty | §1, SR-M.1, SR-M.2, §7 P0-a/b, SR-M.3 note | Neither is reported KILLED. Both remain OPEN on R5b. X10 is OBSOLETE for v2+ |
| A-10 | No requirement weakened | Diff review against v2: SR-5.2 (fallback removed), CP6 (retransmission needs G-SU), SR-7.2 (IND-1 + lease), SR-5.4 (adds (f)) | Only strengthened. v2 SR-4.7(a2) flag renamed as a reason code of `CONSUMED_ANOMALY`, same handling |
| G-1 | No `SENT`/`RECONCILING → EXPIRED` | grep of transitions | Present only as prohibitions |
| G-2 | No in-process fallback; no path for W to write authority state | SR-1.3, SR-1.4, SR-2.7(9), SR-2.8 | Satisfied |
| G-3 | Everything unexecuted is labelled DESIGN / NOT VERIFIED | header, §3 preamble, §10, §12 | Satisfied |

### 13.1 Self-audit (v4)

| # | Check | Method | Result |
|---|---|---|---|
| V4-1 | Every SR block has Positive, Adversarial (or a Tests list split into positive and adversarial cases), Evidence and Close | Script over every `**SR-…**` block in §3 | 0 gaps across 49 SR blocks. SR-5.7 carries Positive and adversarial cases as sub-items of its `Tests:` list, and SR-M.3 states Close after its table (both unchanged from v3) |
| V4-2 | v3 A-8 claim re-checked | Same script on v3 | v3 A-8 was **inaccurate** for SR-7.2, 7.3, 7.4 (no Evidence line). Corrected (E-02) |
| V4-3 | Key-ownership consistency (§2.2 / KO-3 / SR-1.2) | Manual cross-read | Was inconsistent in v3 (K_V lease missing in SR-1.2). Fixed (E-03) |
| V4-4 | KO rule range consistency (SR-3.4 / §9 item 5 / P0-e) | grep `KO-1` | Was KO-1…4 in SR-3.4 vs KO-1…5 in §9. Fixed to KO-1…5 (E-04) |
| V4-5 | No requirement weakened | Every v4 edit is an insertion, except E-03 and E-04, which widen scope | Only additions and strengthenings |
| V4-6 | No BLOCKER changed status; no capability assumed | §11, §11.1 | 12 BLOCKERs unchanged. All §11.1 defaults labelled DRAFT / NOT ADOPTED |
| V4-7 | X06 / X10 honesty | §1, SR-M.1, SR-M.2 | Unchanged: neither reported KILLED |
| V4-8 | Inputs intact | `sha256sum -c SHA256SUMS` on v1, v2, v3 before editing | OK ×3 |

### 13.2 Self-audit (v5)

PASS = the stated document check found no defect. It is **not** a claim that the design is correct or implementable. BLOCKED = cannot be satisfied by a document. FAIL = defect found and left open.

| # | Category | Check | Method | Result |
|---|---|---|---|---|
| V5-1 | 1 Structural | Every SR has Positive, Adversarial (or Tests), Evidence, Close | Script over every `**SR-…**` block in §3 (as V4-1) | PASS (see delivery report for the run output). Template completeness says nothing about semantics |
| V5-2 | 2 Cross-reference | Every test named in SR-M.3 is defined in an SR or §5.1; every M row has a killing test and a reason; every §11 BLOCKER appears in §9 item 10 and §14; every DT has requirements | Script: extract `RT-…`, `M-…`, `Q…`, `DT-…` tokens and compare sets | PASS (run output in the delivery report) |
| V5-3 | 3 State machine | No `RECONCILING → SENT` edge; no `SENT(n)` notation left in normative text; `CONSUMED_ANOMALY` has no outgoing edge to `MAPPED`, `RETRY_PREPARED` or `DISPATCHED`; no `SENT`/`RECONCILING → EXPIRED/REVOKED`; Tier-L has no temp-adoption edge | Script grep over §5, §6 plus manual read of §6.1, §6.2, §6.4 against SR-6.2–6.4, SR-7.2, SR-5.2 | PASS on the document. Manual read only; no model checking was done |
| V5-4 | 3 State machine | Crash table covers every commit step and every recovery-mode commit | Manual: S0–S7 ↔ CP15-0…8; `set_recovery_mode` ↔ CP19; anomaly ↔ CP20 | PASS on the document |
| V5-5 | 4 Mutation spec | Each new mutation names exactly one killing test (or a named test pair) and a reason; positive controls exist for M-A1/A2, M-R1/R2, M-C4/C10, M-G8, M-G12 | Script over the SR-M.3 table + manual review | PASS on the document |
| V5-6 | Non-weakening | Every v5 change against v4 | Manual diff review, change by change (F-01…F-08) | PASS: only additions or narrowing. CP17 kept as a pointer to CP15-5 (same rule, stricter: epoch and seq added). `SENT(n)` replaced by `SENT` + `tx_count`, which removes an exit from `RECONCILING` (stricter). SR-5.2(6) narrowed from "older generation usable with anchor" to "only the S4 temp, exact match"; older archives now never auto-selected |
| V5-7 | Honesty | X06/X10 not KILLED; no BLOCKER removed; Q18 added | grep | PASS |
| V5-8 | 5 Executed evidence | Any SR test, mutation, §4 row, crash drill, G or provider operation | — | **BLOCKED: none executed.** No implementation exists |
| V5-9 | Semantic correctness | Is the design safe and implementable? | Not determinable by document checks | **BLOCKED**: depends on Q1, Q12, Q16, Q18 and independent review |
| V5-10 | Known open item | SR-5.2(5) discards a pending ledger segment at startup; correctness depends on the pending segment being unreleased, which relies on SR-2.8 and Q16 | Manual | Recorded, not a FAIL: covered by RT-C15-0…3 and M-C11, but unverified |

---

### 13.3 Self-audit (v6)

Level of every result: **document**. "PASS (document)" means the stated check over this file found no defect; it says nothing about tests or an implementation. Method details and raw output: `R5c_v6_AUDIT_REPORT.md`.

| # | Category | Check | Method | Result |
|---|---|---|---|---|
| V6-1 | Structural | every SR block has Positive, Adversarial/Tests, Evidence, Close | script | PASS (document) |
| V6-2 | Cross-reference | every mutation row has a killing test, an expected result and a positive control (or an explicit BLOCKED); every new RT is defined outside SR-M.3; every §11 BLOCKER is in §9 item 10, §11.1 and §14 | script | PASS (document), with M-P2 positive control BLOCKED (DOC-G3) |
| V6-3 | State machine | no `RECONCILING → SENT`; no exit from `CONSUMED_ANOMALY`; no anomaly → `NOT_CONSUMED_FINAL`; effect edges E9–E11 match permit P6–P8; every P/E/K/H/L/G edge has a §6.7 row | script + manual | PASS (document) |
| V6-4 | Ordering | Tier-L order has no S4 in SR-5.2, §6.4 and RT-C-ORD-L | script grep + manual | PASS (document) |
| V6-5 | External actions | every external action in §5 has a prerequisite commit and crash rows (§5.3) | manual | PASS (document) except X10 alerts (DOC-G4) |
| V6-6 | F-01 | no path enables anomaly retry or replacement while Q18 is open; admin review, timeout, absent receipt and G records are excluded as EFE | grep + manual over SR-6.2, SR-6.4, SR-7.2, §5, §6, §9 | PASS (document); function DISABLED |
| V6-7 | F-03 | first release has no mode condition; retransmission only in R1-enabled episodes; episode opening atomic | manual | PASS (document) |
| V6-8 | F-06 | tier ordering, temp adoption checks, reason codes, release-after-S6 | manual | PASS (document); S0 BLOCKED (Q19), serialization BLOCKED (Q20) |
| V6-9 | Non-weakening | every v6 change against v5 | manual diff review | PASS (document): additions and narrowing only; SR-6.3 wording correction keeps the same restriction (G-04) |
| V6-10 | Executed evidence | tests, mutations, §4 rows, drills | — | **BLOCKED: none executed** |
| V6-11 | Semantic correctness / implementability | — | not determinable by document checks; reviewed by the authoring agent only | **NOT VERIFIED** |
| V6-12 | Open document items | DOC-G1 (replacement after unreleased expiry), DOC-G2 (EFE IPC), DOC-G3 (M-P2 positive control), DOC-G4 (alert durability) | recorded | recorded `TRACEABILITY_GAP`s, not filled |

### 13.4 Self-audit (v7)

All results are **DOCUMENT level**. No result here is an IMPLEMENTATION PASS. Script checks are structural and cross-reference checks; they are not evidence of semantic correctness. Details: `R5c_v7_AUDIT_REPORT.md`.

| # | Check | Method | Result |
|---|---|---|---|
| V7-1 | No path enables anomaly retry or replacement while Q18 is open | manual read of SR-6.2, SR-6.4, SR-7.2, §5, §6.1, §6.2, §6.7 E7/E7b/E8, §9; grep for `RETRY_PREPARED` edges | DOCUMENT PASS: the only new path (E7b, `request_retry_with_efe`) requires `efe_enabled`, which no production manifest may set before Q18 closes |
| V7-2 | Serialization starts before S0 and ends after S6 | manual read of SR-5.2(2)(12), §6.4, §6.7 H2, CP15-L…CP15-7 | DOCUMENT PASS: L precedes S0a; release of the serializer is in S6b |
| V7-3 | Every committed reference points to a durable, verifiable segment | manual: S0d precedes S1; LR-2, LR-5, LR-11 fail closed; SR-5.2(6) requires the segment for temp adoption | DOCUMENT PASS (depends on Q16 platform semantics) |
| V7-4 | Consistency SR ↔ §6.7 ↔ state machines ↔ crash matrix ↔ mutation matrix ↔ IPC ↔ Q18–Q20 | check script + manual | DOCUMENT PASS (see audit report for script output) |
| V7-5 | EFE atomicity (verify → consume → `RETRY_PREPARED`) | manual: one transaction, no reservation state, CP22 | DOCUMENT PASS |
| V7-6 | Non-weakening vs v6 | manual diff review | DOCUMENT PASS: v6 "discard" of pending segments became "quarantine"; release moved later (S6 → S6b); record gained fields; nothing relaxed |
| V7-7 | Executed evidence | — | **NOT RUN**: no test, mutation or drill |
| V7-8 | Semantic correctness / implementability | — | **NOT VERIFIED**; authoring-agent review only |
| V7-9 | Known open points | — | EFE-8 post-commit conflict handling NOT SPECIFIED; issuer identity NOT DECIDED; Q16 platform semantics; DOC-G1, DOC-G3, DOC-G4 unchanged |

### 13.6 Self-audit (v9; DOCUMENT level only)

| # | Check | Method | Result |
|---|---|---|---|
| V9-1 | Every startup path that reaches SV-9 has fsynced `committed/` and `pending/` after the segment `s` was located | manual walk: SV-6 branch `committed/` → SV-6b; branch LR-4 → S6a, S6b, SV-6b; LR-6/LR-11 → fail | DOCUMENT PASS |
| V9-2 | Crash windows CP15-5, 6, 6a, 6b, 7 each end in serving only after durable directory state | manual vs §5.1 | DOCUMENT PASS (depends on Q16) |
| V9-3 | RT-S12/M-S12 present, cross-referenced, positive control named | `v9check.py` | see audit report |
| V9-4 | Executed evidence | — | **NOT RUN** |

### 13.5 Self-audit (v8; DOCUMENT level only)

| # | Check | Method | Result |
|---|---|---|---|
| V8-1 | A transaction committed at S6 (Tier-L) / S4 (Tier-A) and interrupted before S6b is recoverable without a deadlock | manual walk of SV-1…SV-9 for crash points CP15-6, CP15-6a, CP15-6b, CP15-5 | DOCUMENT PASS: SV-5 checks only `1…s−1`; SV-6 finalises `s`; SV-7 checks the full chain afterwards |
| V8-2 | No pending segment is accepted by name alone | manual: SV-6 exact-match list | DOCUMENT PASS |
| V8-3 | Digest definitions are non-recursive | manual: item 1, S0b | DOCUMENT PASS |
| V8-4 | EFE signature and revocation bound to one manifest version | manual: EFE-7, atomic step 2, manifest loads serialized (SR-5.2(12)) | DOCUMENT PASS |
| V8-5 | No path enables EFE while EFE-8 / R-EFE-RES are open | manual: EFE-8 row, §9 item 13, Q18 | DOCUMENT PASS (function DISABLED) |
| V8-6 | Structural / cross-reference script | `v8check.py` | see `R5c_v8_AUDIT_REPORT.md`; not semantic evidence |
| V8-7 | Executed evidence | — | **NOT RUN** |
| V8-8 | Semantic correctness | — | **NOT VERIFIED**; authoring-agent review only |

## 14. Remaining blockers and residuals (explicit)

Blockers (gate §9 item 10): Q1, Q5, Q6, Q7, Q8b, Q9, Q11, Q12, Q14, Q15, Q16, Q17, Q18, Q19, Q20.

Functional blocks in force under this design:
- Promotion is disabled (Q15).
- IND-0 effects cannot reach `OBSERVED_SUCCESS` (Q11).
- Gateway R1 and R2 are disabled, so only the R3 hold applies (Q1).
- Providers without lease support cannot reach `OBSERVED_*` (Q14).
- Retry and replacement after `CONSUMED_ANOMALY` are DISABLED (Q18).
- HWM/ledger commit design (SR-5.2(2)(11)(12)) is specified but unevidenced (Q19, Q20, Q16); no implementation may claim conformance without RT-S*/RT-C16-* evidence.
- EFE (`request_retry_with_efe`) is DISABLED in every production manifest (Q18).
- Recovery modes cannot be switched within an episode (no transition protocol specified).

Residual risk register (v6; each needs a named risk owner if accepted):

| ID | Residual | Bound / mitigation | Source |
|---|---|---|---|
| R-CLK-1 | late acceptance after a tolerated restart rollback | ≤ `rollback_tol` (Q5) | SR-5.7 |
| R-STORE-L | store-level rollback under Tier-L | none locally; Tier-A or signed acceptance | SR-5.6 |
| R-IND1 | malicious IND-1 provider | SR-7.4 only (BLOCKED, Q15) | Area 8 |
| R-GCLK-1 | G or K_G holder back-dates `consumed_at` consistently | G-SU-1a…1e evidence (Q1) | SR-6.1 |
| R-ANOM | an anomalous consumption may have executed; the effect stays `UNKNOWN` indefinitely | availability only; safe by refusal (Q18) | SR-7.2(c) |
| R-PRIV | kernel, hypervisor, root or admin compromise | out of scope | Area 8 |
| R-EFE-RES | a compromised protected resource signs a refusal record or journal checkpoint and executes anyway | none at V; resource integrity is outside R5c | SR-7.2 EFE-5/6 |
| R-LOCK | platform advisory locks not honoured (e.g. some network filesystems) | Q8b/Q16 platform evidence | SR-5.2(12) |

The list below is kept from v5 for continuity:
- R-CLK-1, bounded by `rollback_tol` (SR-5.7).
- Store-level rollback under Tier-L (SR-5.6).
- A malicious IND-1 provider (Area 8 residual 1).
- R-GCLK-1: back-dating of `consumed_at` by G or a K_G holder with a self-consistent log (SR-6.1; only G-SU-1a…1e evidence mitigates it).
- Kernel, hypervisor or admin compromise.

Evidence gaps: §12 (inherited chat-only results, including X06 and X10; nothing in v3, v4, v5 or v6 executed).

Next actions for the owner, in order: answer Q8b, then Q9, then the remaining rows of §11.1. The first executable work that does not need any BLOCKER answer is P0-a/P0-b (X06 and X10 regression tests on the R5b code, SR-M.1/SR-M.2) on an independent non-root runner.

**Verdict: BLOCKED / DESIGN ONLY / NOT VERIFIED.**
