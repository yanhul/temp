# R5c P1 — Runtime test report (process-level)

**Independence limitation:** run by the same agent that wrote `core/r5c_vstore.py`. The tests in `/tmp/test_r5c_independent.py` were written fresh for this run, but this is not an independent reviewer.
**Nature of every test here: PROCESS-LEVEL** (injected exceptions, real ext4 syscalls, process-internal restarts). **None is a power-loss / crash-durability test.** RT-S12, M-S12, RT-S8: **NOT RUN** (no block-level harness).

## A. Environment and baseline
| Item | Value |
|---|---|
| Worktree | `/home/claude/yanhul/aios-wip-r5c`, branch `wip/r5c-v9-p1`, HEAD `665e73a1c4a9a8c283d28becd0a15adc6efd0f17` |
| Source under test | `core/r5c_vstore.py` sha256 `79adaa7283a743f2bfaa5b78c2eaae97b1ad0cc011607366133405ee6957895c` (untracked WIP file) |
| Tests | `tests/test_r5c_vstore.py` sha256 `a202535422c1846e770fd4bfffef0a760ee33c9f6dfde9e55910586f14853c9f` |
| Python / pytest / OS | Python 3.13.18 · pytest 9.1.1 · Linux 6.18.44-fc-v1252 x86_64 · ext4 · **uid 0 (root)** |
| `git status --short` | untracked: `core/r5c_vstore.py`, `tests/test_r5c_vstore.py`, `tests/r5c_p2/`, plus pre-existing `__pycache__/` dirs |

| Command | Exit | Result (this run) |
|---|---|---|
| `python -m pytest -q tests/test_r5c_vstore.py` | 0 | 45 passed in 1.90s |
| `python -m pytest -q` (full suite) | 0 | 960 passed, 27 skipped, 1 warning in 31.77s |
Note: these two runs write `__pycache__` inside the worktree (pre-existing untracked cache dirs). The B–D run used `PYTHONDONTWRITEBYTECODE=1 -p no:cacheprovider`; repository state was hashed before and after (`git status --untracked-files=all` excluding `__pycache__`): **unchanged**; 0 new `.pyc` files.

B–D command:
```
cd /home/claude/yanhul/aios-wip-r5c
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$PWD python -m pytest -q -p no:cacheprovider -s -rA --rootdir=/tmp --tb=long /tmp/test_r5c_independent.py
→ exit 1: 11 failed, 4 passed in 0.24s
```
Test file sha256 `7dc3ab03e17cbb3e97b5708468455bcb935e2e9645a2cb805e3c59ac6e4c00a3`; full raw output (tracebacks) in the appendix, sha256 `20ec575c27fe5a777d007b4fe68c2f180af63580bb7259f9fbbf3b1a8c0bee70`.

## B. F1 — quarantine collision → SERVING that cannot commit: **REPRODUCED**
Procedure (through `startup_recover`, `VServer.start/handle`, `VStore.commit`; the quarantine function is never called directly):
1. Commit #1 with an `FsOps` that raises at S3 (first fsync of `hwm/`) → `FAIL_STOPPED (OSError EIO injected crash at S3)`. FS: `hwm/tmp.7.1` (410 B) and `ledger/pending/seg.7.1.57a6…` (205 B) remain.
2. Pre-create `ledger/quarantine/hwm.tmp.7.1` (12 B, `PRE-EXISTING`).
3. Restart #1 → **`SERVING`**; log: `QUARANTINED pending/seg.7.1.57a6…`, `QUARANTINE_FAILED hwm/tmp.7.1: [Errno 17] File exists`. Pre-existing quarantine file unchanged (no overwrite).
4. First request → `UNAVAILABLE / CLOCK_STATE_UNAVAILABLE`; server `UNAVAILABLE`, diagnostic `FAIL_STOPPED`, cause `FileExistsError … hwm/tmp.7.1` (S1 create-exclusive); `served = 0`. A new orphan `pending/seg.7.1.e748…` is left.
5. Restart #2 → **`SERVING`** again (that orphan is quarantined, `hwm/tmp.7.1` still cannot be) → first request → `UNAVAILABLE`, `FAIL_STOPPED`, `served = 0`.
| Test | Verdict |
|---|---|
| `test_F1_quarantine_collision` (asserts the observed defect behaviour) | PASS → **F1 REPRODUCED** |
| `test_F1_against_candidate_INV_Q` (asserts "SERVING ⇒ commit succeeds"; INV-Q is a non-normative candidate) | **FAIL** — `INV-Q violated: SERVING but commit -> UNAVAILABLE, diag=FAIL_STOPPED` |
Filesystem state before/after each step: appendix lines `[after crash at S3]`, `[before restart#1]`, `[after restart#1]`, `[after commit attempt]`, `[after restart#2 + commit]`.

## C. F2 — non-`ClockStateUnavailable` errors escape startup: **REPRODUCED** (4/4 FAIL)
| Injection | `start()` returned? | Exception escaped | Final state | `handle()` | Served | Verdict |
|---|---|---|---|---|---|---|
| `PermissionError` from `listdir(committed)` | no | `PermissionError [Errno 13]` | `RECOVERING` | UNAVAILABLE | 0 | **FAIL** |
| `AttributeError` (no `renameat2`) during LR-4 finalisation | no | `AttributeError: undefined symbol: renameat2` | `RECOVERING` | UNAVAILABLE | 0 | **FAIL** |
| `AttributeError` (no `renameat2`) during SV-8 quarantine (quarantine catches only `OSError`) | no | `AttributeError` | `RECOVERING` | UNAVAILABLE | 0 | **FAIL** (new detail vs audit) |
| `OSError ENOLCK` from `flock` | no | `OSError [Errno 37]` | `RECOVERING` | UNAVAILABLE | 0 | **FAIL** |
Safety: no request served in any case. Contract: SR-5.2(4a) requires fail-closed `CLOCK_STATE_UNAVAILABLE`; the server instead raises and stays `RECOVERING`.

## D. F3 — `VServer.handle()` input handling: **REPRODUCED, and more severe than the audit stated**
| Input | Response / exception | Committed? | Restart afterwards | Verdict |
|---|---|---|---|---|
| `records = "abc"` (not a list) | `OK seq 1` | **yes** | **`UNAVAILABLE / LEDGER_SEGMENT_CORRUPT`** | **FAIL — new, severe** |
| `records = None` | `OK seq 1` | **yes** | **`UNAVAILABLE / LEDGER_SEGMENT_CORRUPT`** | **FAIL — new, severe** |
| `records = [1.5]` | `ValueError: floats not allowed` escapes | no | SERVING | FAIL (exception escapes; no state change) |
| `records = [b"x"]` | `ValueError: unsupported type bytes` escapes | no | SERVING | FAIL (same) |
| extra request fields (`hwm_override`, `keys`) | `OK seq 1` (fields ignored) | yes | SERVING | PASS of this test's checks; closed schema (SR-2.2) not enforced — VServer is a P1 stub (G9) |
| missing `decision_time_ms` | `REJECTED / INVALID_DECISION_TIME` | no | SERVING | PASS |
| `decision_time_ms = "100"` | `REJECTED / INVALID_DECISION_TIME` | no | SERVING | PASS |
| request `"not-a-dict"` | `AttributeError: 'str' object has no attribute 'get'` escapes | no | SERVING | FAIL (exception escapes; no state change) |
| request `None` | `AttributeError` escapes | no | SERVING | FAIL (same) |
| "record missing a required field" | — | — | — | **BLOCKED**: neither v9 nor the implementation defines a record schema, so there is no required field to omit |

**New finding (call it F3-a):** `VStore.commit` accepts any JSON-serialisable `records` value (L402 checks only `canonical(records)`), while `parse_segment` requires a list. A single request with non-list `records` is committed, its outcome is released as `OK`, and the next startup fails closed with `LEDGER_SEGMENT_CORRUPT` — permanently, without operator action. This breaks the v9 rule that a committed reference must point to a segment that verifies, and in the real design W reaches V through requests, so W could make V unavailable permanently. Severity suggested: **High (availability; committed-but-unverifiable state)**. No integrity or authority bypass was observed (the bad segment is rejected, not trusted).

## E. Summary
| Item | Verdict |
|---|---|
| P1 suite (`tests/test_r5c_vstore.py`) | PASS (45/45), process-level |
| Full suite | PASS (960 passed, 27 skipped) |
| F1 reproduction | **REPRODUCED**; candidate INV-Q **FAIL** |
| F2 (3 injection kinds, 4 cases) | **FAIL** (all reproduced) |
| F3 (malformed input) | **FAIL**; new F3-a (non-list `records` bricks the store) |
| F3 "missing required record field" | BLOCKED (no schema defined) |
| RT-S12 / M-S12 / RT-S8 | **NOT RUN** (no block-level harness) |
No source, spec or repository file was modified; nothing committed or pushed. R5c remains **BLOCKED / NOT VERIFIED**; Q12, Q18-B, Q18-C BLOCKED.

## Appendix — raw output of the B–D run (`/tmp/r5c_indep_BCD.txt`)
```

commit#1: FAIL_STOPPED OSError: [Errno 5] injected crash at S3: '/tmp/pytest-of-root/pytest-9/test_F1_quarantine_collision0/store/hwm'

[after crash at S3] {"hwm": "dir", "hwm/current": 249, "hwm/tmp.7.1": 410, "ledger": "dir", "ledger/LOCK": 0, "ledger/committed": "dir", "ledger/pending": "dir", "ledger/pending/seg.7.1.57a60c3e62fd07995e0a0e1f722afada": 205, "ledger/quarantine": "dir"}

[before restart#1] {"hwm": "dir", "hwm/current": 249, "hwm/tmp.7.1": 410, "ledger": "dir", "ledger/LOCK": 0, "ledger/committed": "dir", "ledger/pending": "dir", "ledger/pending/seg.7.1.57a60c3e62fd07995e0a0e1f722afada": 205, "ledger/quarantine": "dir", "ledger/quarantine/hwm.tmp.7.1": 12}
restart#1 state: SERVING log: [('QUARANTINED', '/tmp/pytest-of-root/pytest-9/test_F1_quarantine_collision0/store/ledger/pending/seg.7.1.57a60c3e62fd07995e0a0e1f722afada'), ('QUARANTINE_FAILED', "/tmp/pytest-of-root/pytest-9/test_F1_quarantine_collision0/store/hwm/tmp.7.1: [Errno 17] File exists: '/tmp/pytest-of-root/pytest-9/test_F1_quarantine_collision0/store/ledger/quarantine/hwm.tmp.7.1'")]

[after restart#1] {"hwm": "dir", "hwm/current": 249, "hwm/tmp.7.1": 410, "ledger": "dir", "ledger/LOCK": 0, "ledger/committed": "dir", "ledger/pending": "dir", "ledger/quarantine": "dir", "ledger/quarantine/hwm.tmp.7.1": 12, "ledger/quarantine/pending.seg.7.1.57a60c3e62fd07995e0a0e1f722afada": 205}
commit after restart#1: {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'} | server state: UNAVAILABLE FAIL_STOPPED | fail_stopped: FileExistsError: [Errno 17] File exists: '/tmp/pytest-of-root/pytest-9/test_F1_quarantine_collision0/store/hwm/tmp.7.1' | served: 0

[after commit attempt] {"hwm": "dir", "hwm/current": 249, "hwm/tmp.7.1": 410, "ledger": "dir", "ledger/LOCK": 0, "ledger/committed": "dir", "ledger/pending": "dir", "ledger/pending/seg.7.1.e7486e3cfb712f53e7ea715b828516d9": 205, "ledger/quarantine": "dir", "ledger/quarantine/hwm.tmp.7.1": 12, "ledger/quarantine/pending.seg.7.1.57a60c3e62fd07995e0a0e1f722afada": 205}
restart#2 state: SERVING | commit: {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'} | diag: FAIL_STOPPED | served: 0

[after restart#2 + commit] {"hwm": "dir", "hwm/current": 249, "hwm/tmp.7.1": 410, "ledger": "dir", "ledger/LOCK": 0, "ledger/committed": "dir", "ledger/pending": "dir", "ledger/pending/seg.7.1.6fddac6b979e8bc0566aa5de3a0070b6": 205, "ledger/quarantine": "dir", "ledger/quarantine/hwm.tmp.7.1": 12, "ledger/quarantine/pending.seg.7.1.57a60c3e62fd07995e0a0e1f722afada": 205, "ledger/quarantine/pending.seg.7.1.e7486e3cfb712f53e7ea715b828516d9": 205}
.F
F2a: {'returned': None, 'exception': "PermissionError: [Errno 13] injected: '/tmp/pytest-of-root/pytest-9/test_F2a_listdir_permissionerr0/store/ledger/committed'", 'state': 'RECOVERING', 'diag': None, 'handle': {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'}, 'served': 0}
F
[F2b before restart (pending, not finalised)] {"hwm": "dir", "hwm/current": 410, "ledger": "dir", "ledger/LOCK": 0, "ledger/committed": "dir", "ledger/pending": "dir", "ledger/pending/seg.7.1.51f0c0ba9ff0ce5e2c8b5224839ff2e1": 198, "ledger/quarantine": "dir"}
F2b: {'returned': None, 'exception': 'AttributeError: undefined symbol: renameat2', 'state': 'RECOVERING', 'diag': None, 'handle': {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'}, 'served': 0}
F
F2b2: {'returned': None, 'exception': 'AttributeError: undefined symbol: renameat2', 'state': 'RECOVERING', 'diag': None, 'handle': {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'}, 'served': 0}
F
F2c: {'returned': None, 'exception': 'OSError: [Errno 37] injected: no locks available', 'state': 'RECOVERING', 'diag': None, 'handle': {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'}, 'served': 0}
F
F3 records_not_list_str: resp={'status': 'OK', 'seq': 1} exc=None seq_after=1 files_changed=True restart=UNAVAILABLE diag=LEDGER_SEGMENT_CORRUPT
F
F3 records_none: resp={'status': 'OK', 'seq': 1} exc=None seq_after=1 files_changed=True restart=UNAVAILABLE diag=LEDGER_SEGMENT_CORRUPT
F
F3 records_float: resp=None exc=ValueError: floats not allowed seq_after=0 files_changed=False restart=SERVING diag=None
F
F3 records_bytes: resp=None exc=ValueError: unsupported type bytes seq_after=0 files_changed=False restart=SERVING diag=None
F
F3 extra_fields: resp={'status': 'OK', 'seq': 1} exc=None seq_after=1 files_changed=True restart=SERVING diag=None
.
F3 missing_decision_time: resp={'status': 'REJECTED', 'reason_code': 'INVALID_DECISION_TIME'} exc=None seq_after=0 files_changed=False restart=SERVING diag=None
.
F3 decision_time_str: resp={'status': 'REJECTED', 'reason_code': 'INVALID_DECISION_TIME'} exc=None seq_after=0 files_changed=False restart=SERVING diag=None
.
F3 request_not_dict: resp=None exc=AttributeError: 'str' object has no attribute 'get' seq_after=0 files_changed=False restart=SERVING diag=None
F
F3 request_none: resp=None exc=AttributeError: 'NoneType' object has no attribute 'get' seq_after=0 files_changed=False restart=SERVING diag=None
F
=================================== FAILURES ===================================
_______________________ test_F1_against_candidate_INV_Q ________________________

root = '/tmp/pytest-of-root/pytest-9/test_F1_against_candidate_INV_0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f013b0>, b'{"epoch":7,"type":"...\xdc\x02\xd2\xb86\x84i\x97\x1f\x18w\xf3d\xed\xdd2\xb3\xd6\xb42x@\x8c*a\x9a\xea\x9a\x1a\xe9\x9d\x18T\xe8\x04\xb0\t\x06')

    def test_F1_against_candidate_INV_Q(root, ka):
        """Candidate invariant INV-Q (non-normative, OPEN): a SERVING V must be able to commit.
        Expected to FAIL on the current implementation if F1 is real."""
        L = vs.Layout(root)
        st = start(root, ka, fs=CrashAtS3())
        with pytest.raises(vs.ClockStateUnavailable):
            st.commit([], 100)
        st.close()
        open(os.path.join(L.quarantine, "hwm.tmp.7.1"), "wb").write(b"X")
        srv = vs.VServer(lambda: start(root, ka))
        if srv.start() == "SERVING":
            r = srv.handle({"records": [], "decision_time_ms": 200})
            srv.store.close()
>           assert r["status"] == "OK", f"INV-Q violated: SERVING but commit -> {r}, diag={srv.diagnostic}"
E           AssertionError: INV-Q violated: SERVING but commit -> {'status': 'UNAVAILABLE', 'reason_code': 'CLOCK_STATE_UNAVAILABLE'}, diag=FAIL_STOPPED
E           assert 'UNAVAILABLE' == 'OK'
E             
E             - OK
E             + UNAVAILABLE

/tmp/test_r5c_independent.py:116: AssertionError
_______________________ test_F2a_listdir_permissionerror _______________________

root = '/tmp/pytest-of-root/pytest-9/test_F2a_listdir_permissionerr0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f01730>, b'{"epoch":7,"type":"...w\xb6\xe5\xc7d{va-q`\x92S>H\x0c\xa4\xcb\xd9&\xe2r\xad\xcb\x07\xf2x\xc6\xd41W]\xd3\x03\xf0\'&\x1a\x13m\xa2\xf3\x89\x07')

    def test_F2a_listdir_permissionerror(root, ka):
        class BadList(vs.FsOps):
            def listdir(self, p):
                if p.endswith("committed"):
                    raise PermissionError(errno.EACCES, "injected", p)
                return super().listdir(p)
        o = _outcome(vs.VServer(lambda: start(root, ka, fs=BadList())))
        print("\nF2a:", o)
        assert o["served"] == 0
>       assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o
E       AssertionError: {'returned': None, 'exception': "PermissionError: [Errno 13] injected: '/tmp/pytest-of-root/pytest-9/test_F2a_listdir_permissionerr0/store/ledger/committed'", 'state': 'RECOVERING', 'diag': None, ...}
E       assert ("PermissionError: [Errno 13] injected: '/tmp/pytest-of-root/pytest-9/test_F2a_listdir_permissionerr0/store/ledger/committed'" is None)

/tmp/test_r5c_independent.py:139: AssertionError
___________________ test_F2b_rename_primitive_missing_in_lr4 ___________________

root = '/tmp/pytest-of-root/pytest-9/test_F2b_rename_primitive_miss0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f01130>, b'{"epoch":7,"type":"...\xb2\x98\x96/\x0f\xbdZ7\xad\xc7\xbf\x91\xe1{\xb3\x84j\xe2%\x0b5\x96\x9c\xd6z\x9ao\xb8\xaf&\xe3\xf3\xae\x8f]U9\x04\x00')

    def test_F2b_rename_primitive_missing_in_lr4(root, ka):
        class FailS6a(vs.FsOps):
            def rename_noreplace(self, s, d):
                if "/committed/" in d:
                    raise OSError(errno.EIO, "injected crash at S6a", d)
                super().rename_noreplace(s, d)
        st = start(root, ka, fs=FailS6a())
        with pytest.raises(vs.ClockStateUnavailable):
            st.commit([], 100)
        st.close()
        show("F2b before restart (pending, not finalised)", root)
    
        class NoPrimitive(vs.FsOps):
            def rename_noreplace(self, s, d):
                raise AttributeError("undefined symbol: renameat2")
        o = _outcome(vs.VServer(lambda: start(root, ka, fs=NoPrimitive())))
        print("F2b:", o)
        assert o["served"] == 0
>       assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o
E       AssertionError: {'returned': None, 'exception': 'AttributeError: undefined symbol: renameat2', 'state': 'RECOVERING', 'diag': None, ...}
E       assert ('AttributeError: undefined symbol: renameat2' is None)

/tmp/test_r5c_independent.py:160: AssertionError
_______________ test_F2b2_rename_primitive_missing_in_quarantine _______________

root = '/tmp/pytest-of-root/pytest-9/test_F2b2_rename_primitive_mis0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f01bd0>, b'{"epoch":7,"type":"...ff\xa6\xf7I\xae\xe5_\xc3\xf3B\xedOc\x9a\xcf\x98 \xbeG\xd6:\xaa\xe1\xa7\x93\xa2\x1cUh.c\x84f\x1f\xf1\x18\xb2\xa1]d\x03')

    def test_F2b2_rename_primitive_missing_in_quarantine(root, ka):
        st = start(root, ka, fs=CrashAtS3())
        with pytest.raises(vs.ClockStateUnavailable):
            st.commit([], 100)
        st.close()
    
        class NoPrimitive(vs.FsOps):
            def rename_noreplace(self, s, d):
                raise AttributeError("undefined symbol: renameat2")
        o = _outcome(vs.VServer(lambda: start(root, ka, fs=NoPrimitive())))
        print("\nF2b2:", o)
        assert o["served"] == 0
>       assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o
E       AssertionError: {'returned': None, 'exception': 'AttributeError: undefined symbol: renameat2', 'state': 'RECOVERING', 'diag': None, ...}
E       assert ('AttributeError: undefined symbol: renameat2' is None)

/tmp/test_r5c_independent.py:175: AssertionError
____________________ test_F2c_flock_oserror_not_ewouldblock ____________________

root = '/tmp/pytest-of-root/pytest-9/test_F2c_flock_oserror_not_ewo0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f01f50>, b'{"epoch":7,"type":"...\xfe\xbf8\x0cN\xe2(\xad\xb7\xb3^\xbc7\xd1\xe3'}#\xde\x95\x12\xef\x14Bz\xe8\xc3\x9c\xb48\x11\x05\xd21\xb7\x8a2\x11\x03")
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7f8d22056650>

    def test_F2c_flock_oserror_not_ewouldblock(root, ka, monkeypatch):
        def bad_flock(fd, op):
            raise OSError(errno.ENOLCK, "injected: no locks available")
        monkeypatch.setattr(vs.fcntl, "flock", bad_flock)
        o = _outcome(vs.VServer(lambda: start(root, ka)))
        monkeypatch.setattr(vs.fcntl, "flock", fcntl.flock)
        print("\nF2c:", o)
        assert o["served"] == 0
>       assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o
E       AssertionError: {'returned': None, 'exception': 'OSError: [Errno 37] injected: no locks available', 'state': 'RECOVERING', 'diag': None, ...}
E       assert ('OSError: [Errno 37] injected: no locks available' is None)

/tmp/test_r5c_independent.py:186: AssertionError
__________________ test_F3_handle[records_not_list_str-req0] ___________________

root = '/tmp/pytest-of-root/pytest-9/test_F3_handle_records_not_lis0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f02270>, b'{"epoch":7,"type":"...97\xf8m\xe9\xcf`\xe7V\xf9`\\\n\xb6V\xb0\x1f#\xfc\xefx\xf3a\x1d\xbb5\xd5\xa6E\xfd\xc9\x13\xd6\\\xdd3X>\x956\n<\x1c\x02')
label = 'records_not_list_str'
req = {'records': 'abc', 'decision_time_ms': 100}

    @pytest.mark.parametrize("label,req", [
        ("records_not_list_str", {"records": "abc", "decision_time_ms": 100}),
        ("records_none", {"records": None, "decision_time_ms": 100}),
        ("records_float", {"records": [1.5], "decision_time_ms": 100}),
        ("records_bytes", {"records": [b"x"], "decision_time_ms": 100}),
        ("extra_fields", {"records": [], "decision_time_ms": 100, "hwm_override": 0, "keys": "x"}),
        ("missing_decision_time", {"records": []}),
        ("decision_time_str", {"records": [], "decision_time_ms": "100"}),
        ("request_not_dict", "not-a-dict"),
        ("request_none", None),
    ])
    def test_F3_handle(root, ka, label, req):
        srv = vs.VServer(lambda: start(root, ka))
        assert srv.start() == "SERVING"
        before = snapshot(root)
        try:
            resp, exc = srv.handle(req), None
        except BaseException as e:        # noqa: BLE001
            resp, exc = None, f"{type(e).__name__}: {e}"
        seq_after = srv.store.base.seq
        after = snapshot(root)
        srv.store.close()
        # restart to see whether what was written is recoverable
        srv2 = vs.VServer(lambda: start(root, ka))
        st2 = srv2.start()
        if srv2.store:
            srv2.store.close()
        print(f"\nF3 {label}: resp={resp} exc={exc} seq_after={seq_after} files_changed={before != after} "
              f"restart={st2} diag={srv2.diagnostic}")
        # Safety expectations: a malformed request must not commit, and the store must stay startable.
        if label in ("records_not_list_str", "records_none", "records_float", "records_bytes",
                     "request_not_dict", "request_none", "missing_decision_time", "decision_time_str"):
>           assert seq_after == 0, f"{label}: malformed request committed (seq={seq_after})"
E           AssertionError: records_not_list_str: malformed request committed (seq=1)
E           assert 1 == 0

/tmp/test_r5c_independent.py:222: AssertionError
______________________ test_F3_handle[records_none-req1] _______________________

root = '/tmp/pytest-of-root/pytest-9/test_F3_handle_records_none_re0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f025b0>, b'{"epoch":7,"type":"...6\x91d4F\x83\x18\xc4\x8aK\x80n\xcd\xa1b CR\x1cJ\xd0i7\xa1\xdag\xa49\xa2\xdeIe\xed~"\xdf^\xa2\xd0\x98J\xaf\x92\x04\x07')
label = 'records_none', req = {'records': None, 'decision_time_ms': 100}

    @pytest.mark.parametrize("label,req", [
        ("records_not_list_str", {"records": "abc", "decision_time_ms": 100}),
        ("records_none", {"records": None, "decision_time_ms": 100}),
        ("records_float", {"records": [1.5], "decision_time_ms": 100}),
        ("records_bytes", {"records": [b"x"], "decision_time_ms": 100}),
        ("extra_fields", {"records": [], "decision_time_ms": 100, "hwm_override": 0, "keys": "x"}),
        ("missing_decision_time", {"records": []}),
        ("decision_time_str", {"records": [], "decision_time_ms": "100"}),
        ("request_not_dict", "not-a-dict"),
        ("request_none", None),
    ])
    def test_F3_handle(root, ka, label, req):
        srv = vs.VServer(lambda: start(root, ka))
        assert srv.start() == "SERVING"
        before = snapshot(root)
        try:
            resp, exc = srv.handle(req), None
        except BaseException as e:        # noqa: BLE001
            resp, exc = None, f"{type(e).__name__}: {e}"
        seq_after = srv.store.base.seq
        after = snapshot(root)
        srv.store.close()
        # restart to see whether what was written is recoverable
        srv2 = vs.VServer(lambda: start(root, ka))
        st2 = srv2.start()
        if srv2.store:
            srv2.store.close()
        print(f"\nF3 {label}: resp={resp} exc={exc} seq_after={seq_after} files_changed={before != after} "
              f"restart={st2} diag={srv2.diagnostic}")
        # Safety expectations: a malformed request must not commit, and the store must stay startable.
        if label in ("records_not_list_str", "records_none", "records_float", "records_bytes",
                     "request_not_dict", "request_none", "missing_decision_time", "decision_time_str"):
>           assert seq_after == 0, f"{label}: malformed request committed (seq={seq_after})"
E           AssertionError: records_none: malformed request committed (seq=1)
E           assert 1 == 0

/tmp/test_r5c_independent.py:222: AssertionError
______________________ test_F3_handle[records_float-req2] ______________________

root = '/tmp/pytest-of-root/pytest-9/test_F3_handle_records_float_r0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f028f0>, b'{"epoch":7,"type":"...bH\xee\xd92\xb8\x91\xea\x01\x86\xc1\xf4\x7f\x10\xbdN\xfd\xa6_\x04\xd2\x06'\xd0\x05\x1ai\x1a\xd6\xcdO\xe8\xc3\xf6l\x07")
label = 'records_float', req = {'records': [1.5], 'decision_time_ms': 100}

    @pytest.mark.parametrize("label,req", [
        ("records_not_list_str", {"records": "abc", "decision_time_ms": 100}),
        ("records_none", {"records": None, "decision_time_ms": 100}),
        ("records_float", {"records": [1.5], "decision_time_ms": 100}),
        ("records_bytes", {"records": [b"x"], "decision_time_ms": 100}),
        ("extra_fields", {"records": [], "decision_time_ms": 100, "hwm_override": 0, "keys": "x"}),
        ("missing_decision_time", {"records": []}),
        ("decision_time_str", {"records": [], "decision_time_ms": "100"}),
        ("request_not_dict", "not-a-dict"),
        ("request_none", None),
    ])
    def test_F3_handle(root, ka, label, req):
        srv = vs.VServer(lambda: start(root, ka))
        assert srv.start() == "SERVING"
        before = snapshot(root)
        try:
            resp, exc = srv.handle(req), None
        except BaseException as e:        # noqa: BLE001
            resp, exc = None, f"{type(e).__name__}: {e}"
        seq_after = srv.store.base.seq
        after = snapshot(root)
        srv.store.close()
        # restart to see whether what was written is recoverable
        srv2 = vs.VServer(lambda: start(root, ka))
        st2 = srv2.start()
        if srv2.store:
            srv2.store.close()
        print(f"\nF3 {label}: resp={resp} exc={exc} seq_after={seq_after} files_changed={before != after} "
              f"restart={st2} diag={srv2.diagnostic}")
        # Safety expectations: a malformed request must not commit, and the store must stay startable.
        if label in ("records_not_list_str", "records_none", "records_float", "records_bytes",
                     "request_not_dict", "request_none", "missing_decision_time", "decision_time_str"):
            assert seq_after == 0, f"{label}: malformed request committed (seq={seq_after})"
        assert st2 == "SERVING", f"{label}: store not startable after request ({srv2.diagnostic})"
>       assert exc is None, f"{label}: exception escaped handle(): {exc}"
E       AssertionError: records_float: exception escaped handle(): ValueError: floats not allowed
E       assert 'ValueError: floats not allowed' is None

/tmp/test_r5c_independent.py:224: AssertionError
______________________ test_F3_handle[records_bytes-req3] ______________________

root = '/tmp/pytest-of-root/pytest-9/test_F3_handle_records_bytes_r0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f02c30>, b'{"epoch":7,"type":"...3/\x1a',=\xc8c\x8d\xdfw\x7f\xc6r1\xc3\x1c\xa2V2\x1d\x1a](^s\xc3\xe5\x0b]\xb7\x06\xb6\x11S\x0cO\\\xa3\xc7@\x13\xf2\x04")
label = 'records_bytes', req = {'records': [b'x'], 'decision_time_ms': 100}

    @pytest.mark.parametrize("label,req", [
        ("records_not_list_str", {"records": "abc", "decision_time_ms": 100}),
        ("records_none", {"records": None, "decision_time_ms": 100}),
        ("records_float", {"records": [1.5], "decision_time_ms": 100}),
        ("records_bytes", {"records": [b"x"], "decision_time_ms": 100}),
        ("extra_fields", {"records": [], "decision_time_ms": 100, "hwm_override": 0, "keys": "x"}),
        ("missing_decision_time", {"records": []}),
        ("decision_time_str", {"records": [], "decision_time_ms": "100"}),
        ("request_not_dict", "not-a-dict"),
        ("request_none", None),
    ])
    def test_F3_handle(root, ka, label, req):
        srv = vs.VServer(lambda: start(root, ka))
        assert srv.start() == "SERVING"
        before = snapshot(root)
        try:
            resp, exc = srv.handle(req), None
        except BaseException as e:        # noqa: BLE001
            resp, exc = None, f"{type(e).__name__}: {e}"
        seq_after = srv.store.base.seq
        after = snapshot(root)
        srv.store.close()
        # restart to see whether what was written is recoverable
        srv2 = vs.VServer(lambda: start(root, ka))
        st2 = srv2.start()
        if srv2.store:
            srv2.store.close()
        print(f"\nF3 {label}: resp={resp} exc={exc} seq_after={seq_after} files_changed={before != after} "
              f"restart={st2} diag={srv2.diagnostic}")
        # Safety expectations: a malformed request must not commit, and the store must stay startable.
        if label in ("records_not_list_str", "records_none", "records_float", "records_bytes",
                     "request_not_dict", "request_none", "missing_decision_time", "decision_time_str"):
            assert seq_after == 0, f"{label}: malformed request committed (seq={seq_after})"
        assert st2 == "SERVING", f"{label}: store not startable after request ({srv2.diagnostic})"
>       assert exc is None, f"{label}: exception escaped handle(): {exc}"
E       AssertionError: records_bytes: exception escaped handle(): ValueError: unsupported type bytes
E       assert 'ValueError: unsupported type bytes' is None

/tmp/test_r5c_independent.py:224: AssertionError
_________________ test_F3_handle[request_not_dict-not-a-dict] __________________

root = '/tmp/pytest-of-root/pytest-9/test_F3_handle_request_not_dic0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f032f0>, b'{"epoch":7,"type":"...'\xe71\xdc\xf6H\xfb-_\x1c\x17W\x95\xf0]\x92,\x9c\xf8V\x90p\xaf\x86\xc8\x87u\xce\xb8\x1a\x04E\x199%]\xdc+\x85D\x05\x0f')
label = 'request_not_dict', req = 'not-a-dict'

    @pytest.mark.parametrize("label,req", [
        ("records_not_list_str", {"records": "abc", "decision_time_ms": 100}),
        ("records_none", {"records": None, "decision_time_ms": 100}),
        ("records_float", {"records": [1.5], "decision_time_ms": 100}),
        ("records_bytes", {"records": [b"x"], "decision_time_ms": 100}),
        ("extra_fields", {"records": [], "decision_time_ms": 100, "hwm_override": 0, "keys": "x"}),
        ("missing_decision_time", {"records": []}),
        ("decision_time_str", {"records": [], "decision_time_ms": "100"}),
        ("request_not_dict", "not-a-dict"),
        ("request_none", None),
    ])
    def test_F3_handle(root, ka, label, req):
        srv = vs.VServer(lambda: start(root, ka))
        assert srv.start() == "SERVING"
        before = snapshot(root)
        try:
            resp, exc = srv.handle(req), None
        except BaseException as e:        # noqa: BLE001
            resp, exc = None, f"{type(e).__name__}: {e}"
        seq_after = srv.store.base.seq
        after = snapshot(root)
        srv.store.close()
        # restart to see whether what was written is recoverable
        srv2 = vs.VServer(lambda: start(root, ka))
        st2 = srv2.start()
        if srv2.store:
            srv2.store.close()
        print(f"\nF3 {label}: resp={resp} exc={exc} seq_after={seq_after} files_changed={before != after} "
              f"restart={st2} diag={srv2.diagnostic}")
        # Safety expectations: a malformed request must not commit, and the store must stay startable.
        if label in ("records_not_list_str", "records_none", "records_float", "records_bytes",
                     "request_not_dict", "request_none", "missing_decision_time", "decision_time_str"):
            assert seq_after == 0, f"{label}: malformed request committed (seq={seq_after})"
        assert st2 == "SERVING", f"{label}: store not startable after request ({srv2.diagnostic})"
>       assert exc is None, f"{label}: exception escaped handle(): {exc}"
E       AssertionError: request_not_dict: exception escaped handle(): AttributeError: 'str' object has no attribute 'get'
E       assert "AttributeError: 'str' object has no attribute 'get'" is None

/tmp/test_r5c_independent.py:224: AssertionError
______________________ test_F3_handle[request_none-None] _______________________

root = '/tmp/pytest-of-root/pytest-9/test_F3_handle_request_none_No0/store'
ka = (<cryptography.hazmat.bindings._rust.openssl.ed25519.Ed25519PublicKey object at 0x7f8d21f018f0>, b'{"epoch":7,"type":"...x807ad\xf4\x1c8\xd9\x8d\xd9\xbb\x91\x0e\x8eX\xc2In(i\x13\x9e\xef\xd6\x8f-\xe5.\x96s\xcaH>BS\xd7,]\xeco\xa8:5#+\xff|\r')
label = 'request_none', req = None

    @pytest.mark.parametrize("label,req", [
        ("records_not_list_str", {"records": "abc", "decision_time_ms": 100}),
        ("records_none", {"records": None, "decision_time_ms": 100}),
        ("records_float", {"records": [1.5], "decision_time_ms": 100}),
        ("records_bytes", {"records": [b"x"], "decision_time_ms": 100}),
        ("extra_fields", {"records": [], "decision_time_ms": 100, "hwm_override": 0, "keys": "x"}),
        ("missing_decision_time", {"records": []}),
        ("decision_time_str", {"records": [], "decision_time_ms": "100"}),
        ("request_not_dict", "not-a-dict"),
        ("request_none", None),
    ])
    def test_F3_handle(root, ka, label, req):
        srv = vs.VServer(lambda: start(root, ka))
        assert srv.start() == "SERVING"
        before = snapshot(root)
        try:
            resp, exc = srv.handle(req), None
        except BaseException as e:        # noqa: BLE001
            resp, exc = None, f"{type(e).__name__}: {e}"
        seq_after = srv.store.base.seq
        after = snapshot(root)
        srv.store.close()
        # restart to see whether what was written is recoverable
        srv2 = vs.VServer(lambda: start(root, ka))
        st2 = srv2.start()
        if srv2.store:
            srv2.store.close()
        print(f"\nF3 {label}: resp={resp} exc={exc} seq_after={seq_after} files_changed={before != after} "
              f"restart={st2} diag={srv2.diagnostic}")
        # Safety expectations: a malformed request must not commit, and the store must stay startable.
        if label in ("records_not_list_str", "records_none", "records_float", "records_bytes",
                     "request_not_dict", "request_none", "missing_decision_time", "decision_time_str"):
            assert seq_after == 0, f"{label}: malformed request committed (seq={seq_after})"
        assert st2 == "SERVING", f"{label}: store not startable after request ({srv2.diagnostic})"
>       assert exc is None, f"{label}: exception escaped handle(): {exc}"
E       AssertionError: request_none: exception escaped handle(): AttributeError: 'NoneType' object has no attribute 'get'
E       assert "AttributeError: 'NoneType' object has no attribute 'get'" is None

/tmp/test_r5c_independent.py:224: AssertionError
==================================== PASSES ====================================
=========================== short test summary info ============================
PASSED ../../../../tmp/test_r5c_independent.py::test_F1_quarantine_collision
PASSED ../../../../tmp/test_r5c_independent.py::test_F3_handle[extra_fields-req4]
PASSED ../../../../tmp/test_r5c_independent.py::test_F3_handle[missing_decision_time-req5]
PASSED ../../../../tmp/test_r5c_independent.py::test_F3_handle[decision_time_str-req6]
FAILED ../../../../tmp/test_r5c_independent.py::test_F1_against_candidate_INV_Q
FAILED ../../../../tmp/test_r5c_independent.py::test_F2a_listdir_permissionerror
FAILED ../../../../tmp/test_r5c_independent.py::test_F2b_rename_primitive_missing_in_lr4
FAILED ../../../../tmp/test_r5c_independent.py::test_F2b2_rename_primitive_missing_in_quarantine
FAILED ../../../../tmp/test_r5c_independent.py::test_F2c_flock_oserror_not_ewouldblock
FAILED ../../../../tmp/test_r5c_independent.py::test_F3_handle[records_not_list_str-req0]
FAILED ../../../../tmp/test_r5c_independent.py::test_F3_handle[records_none-req1]
FAILED ../../../../tmp/test_r5c_independent.py::test_F3_handle[records_float-req2]
FAILED ../../../../tmp/test_r5c_independent.py::test_F3_handle[records_bytes-req3]
FAILED ../../../../tmp/test_r5c_independent.py::test_F3_handle[request_not_dict-not-a-dict]
FAILED ../../../../tmp/test_r5c_independent.py::test_F3_handle[request_none-None]
11 failed, 4 passed in 0.24s
exit=1
```

## Appendix — section A raw output
```
$ git status --short
?? adapters/__pycache__/
?? adapters/kicad/__pycache__/
?? adapters/minimind/__pycache__/
?? adapters/pcb_eda/__pycache__/
?? cli/__pycache__/
?? core/__pycache__/
?? core/r5c_vstore.py
?? research/__pycache__/
?? scripts/__pycache__/
?? tests/__pycache__/
?? tests/r5c_p2/
?? tests/test_r5c_vstore.py
$ git rev-parse HEAD
665e73a1c4a9a8c283d28becd0a15adc6efd0f17
wip/r5c-v9-p1
$ python --version
Python 3.13.18
$ python -m pytest --version
pytest 9.1.1
Linux 6.18.44-fc-v1252 x86_64
0
79adaa7283a743f2bfaa5b78c2eaae97b1ad0cc011607366133405ee6957895c  core/r5c_vstore.py
a202535422c1846e770fd4bfffef0a760ee33c9f6dfde9e55910586f14853c9f  tests/test_r5c_vstore.py
$ python -m pytest -q tests/test_r5c_vstore.py
.............................................                            [100%]
45 passed in 1.90s
exit=0
$ python -m pytest -q
    @pytest.mark.integration

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
960 passed, 27 skipped, 1 warning in 31.77s
exit=0
```
