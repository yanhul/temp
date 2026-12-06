# R5c v9 — P1 implementation report (WIP, fail-closed)

**Overall: R5c remains BLOCKED / NOT VERIFIED.** P1 delivers reviewable code and P1 tests; RT-S12, M-S12 and RT-S8 are not run (P2).

## 1. Branch and baseline
- Spec: `yanhul/temp` `main` @ `2c0f7433567e7f379af2ed7cfae239f27f751bee`, `tests/R5c_L6_VERIFIER_ISOLATION_SPEC_v9.md`, sha256 `82e6f9ccf98b368c40b3e638ee06f29ad9415951c9ef4ff2547691a98474f99b` (read: SR-2.2, SR-5.2 items 1–12 incl. SV-1…SV-9 and LR-1…LR-14, SR-5.6, startup result codes).
- AIOS baseline `665e73a1c4a9a8c283d28becd0a15adc6efd0f17` (= `main`, unchanged; original clone `git status` clean).
- Local branch `wip/r5c-v9-p1` in a separate worktree `/home/claude/yanhul/aios-wip-r5c`. **Nothing committed** (files are untracked), nothing pushed.

## 2. Files added (no existing file modified)
| File | sha256 |
|---|---|
| `core/r5c_vstore.py` (664 lines) | `79adaa7283a743f2bfaa5b78c2eaae97b1ad0cc011607366133405ee6957895c` |
| `tests/test_r5c_vstore.py` (397 lines, 45 test cases) | `a202535422c1846e770fd4bfffef0a760ee33c9f6dfde9e55910586f14853c9f` |
| `tests/r5c_p2/test_rt_s12_m_s12_rt_s8.py` (3 tests, skipped BLOCKED; oracle written down) | `595f62546b553f618a889de18f7f1e0005eda0cbafae5db7d313963d2f7f6b75` |
| `tests/r5c_p2/M_S12_a.diff` (SV-6b removed) | `7c9889c0a0bcb01ec9036c1825e1fceb8356aab11b010db0227dff6f9ed347b9` |
| `tests/r5c_p2/M_S12_b.diff` (SV-6b only in LR-4 branch) | `9a7f41882a5d98e219a0806f68ce8aab9dffeeba374841a720c4f93464e882e1` |
| `tests/r5c_p2/strace_lr4_restart.txt` (syscall order, see §5) | `26555f101a8aada3e240012257cf8f54025093d864d19696ab36510dbf95c746` |
Full diff: `r5c_v9_p1.diff` (1178 lines, sha256 `119bcb0f46219850d4cf45a1c8c73dbcb6298ef18b4a46503fc6a0428374ca18`).

## 3. Source-to-spec mapping (`core/r5c_vstore.py`)
| Spec | Function / lines | Tests |
|---|---|---|
| SR-5.2(1) payload, `d`, seal | `hwm_digest`, `seal`, `build_hwm_file`, `parse_hwm_file` (L311) | `test_current_bitflip_seal`, `test_wrong_seal_key`, `test_current_truncated` |
| L (serializer) | `VStore.commit` L391, `_mutex`; `precheck` = clean refusal before S0a | `test_refusal_before_s0a_writes_nothing`, `test_concurrent_commits_serialized` |
| S0a–S0c | `FsOps.create_excl_write` (O_CREAT\|O_EXCL\|O_NOFOLLOW, 0600, full write, fsync) via `commit` L408–410 | `test_commit_step_order_tier_l` |
| S0d | `fsync_dir(pending)` L411–412 | same |
| S1–S3, S5, S6 | `commit` L414–426 (`rename_onto` only for S5) | same |
| S4 / SV-4 / SR-5.2(6) | **not implemented**: Tier-A refused (`TIER_A_NOT_IMPLEMENTED`, Q12) | `test_tier_a_refused` |
| S6a no-replace | `FsOps.rename_noreplace` L201 (`renameat2(..., RENAME_NOREPLACE)` via ctypes; no fallback) | `test_noreplace_collision_never_overwrites` |
| S6b | `fsync_dir(committed)`, `fsync_dir(pending)` L429–431 | `test_already_committed_segment_recovery` |
| Fail-stop after S0a | `commit` except-block → `fail_stopped`, all later commits refused | collision test, `_crash_at_s6a` |
| S7 release after S6b | `VServer.handle` L649 (response + `serve` event only after `commit` returns) | `test_sv6b_runs_on_every_branch_before_first_serve` |
| SV-1 lock | `startup_recover` L482 (`flock LOCK_EX\|LOCK_NB` on `ledger/LOCK`) | `test_second_process_lock` |
| SV-2 / LR-14 | L497, `_check_dir` | `test_lr14_layout[*]` |
| SV-3 | L505 | `test_current_missing`, `test_wrong_epoch_record` |
| SV-5, LR-7 | L520–537 | `test_lr2…`, `test_lr3…`, `test_lr7…` |
| SV-6, LR-4/5/6/11 | L539–561 | `test_pending_segment_recovery_lr4`, `test_lr5…`, `test_lr11…`, collision test (LR-6) |
| **SV-6b** | L563–572, both branches and genesis, every startup; failure → `SV6B_FSYNC_COMMITTED_FAILED` / `SV6B_FSYNC_PENDING_FAILED` | `test_sv6b_runs_on_every_branch_before_first_serve[genesis/committed/lr4]`, `test_sv6b_failure_fails_closed[16 cases]` |
| SV-7 | L574–581 | all recovery tests |
| SV-8, LR-9/10/12/13 | L583–613 (checks before any quarantine) | `test_lr10…`, `test_lr13…`, `test_tier_l_temp_never_adopted_and_orphans_quarantined` |
| SV-9 + first served request | L615; `VServer.start/handle` L628 | ordering test asserts `SV-6b → fsync committed → fsync pending → SV-7 → SV-9 → serve 1` |
| H1 provisioning (K_A admin tool, never called by startup) | `provision_store` L330 | fixtures |

## 4. Invariants implemented
No fsync/open/rename error is swallowed in commit or startup (quarantine failures are logged and left in place, as SR-5.2(11) requires). No `os.replace` anywhere; `rename_onto` (S5 only) is the specified replace-onto-`current`; S6a uses `RENAME_NOREPLACE` only. Startup never auto-creates directories. Nothing is served until SV-9; `CLOCK_STATE_UNAVAILABLE` → every request gets `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`. Unreferenced pending segments / HWM temps are never parsed as authority; Tier-L never adopts a temp. Strict canonical JSON (no duplicate keys, NaN or floats; byte-exact re-encoding).

## 5. Commands, exit codes, results (UNIT/INTEGRATION TEST)
```
git -C aios worktree add -b wip/r5c-v9-p1 /home/claude/yanhul/aios-wip-r5c 665e73a1c4a9a8c283d28becd0a15adc6efd0f17
python3 -m pytest -q tests/test_r5c_vstore.py                       → 45 passed in 0.31s, exit 0
python3 -m pytest -q -p no:cacheprovider tests/test_r5c_vstore.py tests/r5c_p2  → 45 passed, 3 skipped, exit 0
python3 -m pytest -q -p no:cacheprovider -x tests                    → 960 passed, 27 skipped, 1 warning in 31.92s, exit 0 (whole suite incl. new tests)
strace -f -e trace=openat,fsync,renameat2,rename,write -o strace_lr4_restart.txt python3 /tmp/trace_lr4.py → exit 0
```
Environment: Python 3.13.18, pytest 9.1.1, cryptography 50.0.1, Linux 6.18.44, ext4, **running as root** (so UID_v = 0 and owner checks are trivially satisfied; a non-root two-UID run is needed for §4 evidence).
strace excerpt (LR-4 restart; process-level restart, **not** power loss): `renameat2(pending/seg.3.1.<txid> → committed/seg.3.1, RENAME_NOREPLACE)` → `openat(ledger/committed)`+`fsync` → `openat(ledger/pending)`+`fsync` → `start=SERVING` → first request → `served=1`. This proves call order only, not durability.

Informational only (not M-S12 evidence): applying `M_S12_a.diff` makes 13 of the selected P1 tests fail; `M_S12_b.diff` makes 7 fail (genesis and committed branches lose SV-6b). The original file was restored and its hash re-checked (`79adaa72…`).

## 6. NOT RUN
| Item | Verdict | Reason |
|---|---|---|
| RT-S12 crash-consistency | **NOT RUN / BLOCKED** | no dm-log-writes / CrashMonkey / ALICE here (no device-mapper) |
| M-S12 mutation (vs RT-S12) | **NOT RUN** | needs RT-S12; mutants prepared (`M_S12_a/b.diff`) |
| RT-S8 positive control | **NOT RUN** | needs the same harness |
| Non-root / two-UID run | NOT RUN | environment is root-only |

## 7. BLOCKED points and spec gaps (no semantics invented; PROVISIONAL values isolated in `GAPS`)
G1 canonicalisation rule (SR-2.2 does not define it) · G2 K_V seal algorithm (HMAC-SHA256 provisional) · G3 K_A epoch-record format/digest (Q9) · G4 hex encoding and meaning of `‖` (raw digest bytes provisional) · G5 seq-0 record fields · G6 file-name grammar and root layout (`root/ledger`, `root/hwm`) · G7 committed/pending files of a foreign epoch (not in the LR table; fail-closed `LEDGER_EPOCH_FOREIGN`) · G8 `effective_now` (SR-5.7) out of P1: caller supplies the decision time · G9 IPC/peer attestation (SR-2.1) out of P1: `VServer` is in-process. Plus Tier-A (Q12), Q16 platform evidence, Q18-B/Q18-C (unchanged, BLOCKED). Each G-item makes conformance of the touched element BLOCKED until the spec decides it.

## 8. Differences from spec
- Tier-A path absent (refused). - `VServer` is an in-process loop, not the §5 IPC. - Fail-stop does not hold the mutex forever; it sets `fail_stopped` and refuses every later commit without touching disk (same effect: no other transaction proceeds). - SV-6b also runs at seq 0 (genesis; no segment) — stricter than "both SV-6 branches". - Pending/committed files are checked for owner/mode before being read as authority in SV-5/SV-6 (LR-13 applied earlier than SV-8; stricter).

## 9. Defects found
None in the implementation by the P1 tests. Spec observation: SV-1 does not say what happens if `ledger/LOCK` cannot be opened (implemented as `LEDGER_STORE_LAYOUT_INVALID`, fail-closed). Reproducers: each test name above; run `python3 -m pytest -q tests/test_r5c_vstore.py -k <name>`.

## 10. Results by category
| Category | Verdict |
|---|---|
| DESIGN REVIEW | not re-reviewed; gaps G1–G9 recorded |
| SOURCE REVIEW | implementation exists for Tier-L SV-1…SV-9, L…S6b; review pending (independent) |
| UNIT/INTEGRATION TEST | **PASS** (45/45 P1 tests; full suite 960 passed) — process-level only |
| RT-S12 CRASH-CONSISTENCY | **NOT RUN** (BLOCKED: harness) |
| M-S12 MUTATION | **NOT RUN** |
| RT-S8 POSITIVE CONTROL | **NOT RUN** |

No commit, push, PR, merge, deploy; `main` untouched; no keys, providers or production state touched (the Ed25519 key and seal key in tests are generated test fixtures).
