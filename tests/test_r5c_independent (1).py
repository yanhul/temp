"""Independent runtime tests for R5c P1 (process-level only; NOT power-loss tests).

Run from the worktree root so `core` imports:  python -m pytest -q -p no:cacheprovider -s /tmp/test_r5c_independent.py
Nothing here writes into the repository: stores live under pytest tmp_path."""
import errno
import fcntl
import json
import os

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core import r5c_vstore as vs

SEAL = b"independent-test-seal-key-0001"


@pytest.fixture()
def ka():
    k = Ed25519PrivateKey.generate()
    rec = vs.canonical({"type": vs.EPOCH_TYPE, "epoch": 7})
    return k.public_key(), rec, k.sign(rec)


@pytest.fixture()
def root(tmp_path, ka):
    pub, rec, sig = ka
    r = str(tmp_path / "store")
    vs.provision_store(r, seal_key=SEAL, epoch_record=rec, epoch_signature=sig, ka_public_key=pub, hwm_ms=10)
    return r


def start(root, ka, fs=None):
    pub, rec, sig = ka
    return vs.startup_recover(root, seal_key=SEAL, epoch_record=rec, epoch_signature=sig,
                              ka_public_key=pub, fs=fs or vs.FsOps())


def snapshot(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        for n in sorted(dns + fns):
            p = os.path.join(dp, n)
            out[os.path.relpath(p, root)] = "dir" if os.path.isdir(p) else os.path.getsize(p)
    return dict(sorted(out.items()))


def show(label, root):
    print(f"\n[{label}] " + json.dumps(snapshot(root)))


class CrashAtS3(vs.FsOps):
    """Raise at the first fsync of the HWM directory after S2 (= S3). Startup never fsyncs hwm/, so the
    first such call is S3 of the first commit. Process-level fault, not a power loss."""
    def fsync_dir(self, path):
        if path.endswith("/hwm"):
            raise OSError(errno.EIO, "injected crash at S3", path)
        super().fsync_dir(path)


# ------------------------------------------------------------------ B. F1
def test_F1_quarantine_collision(root, ka):
    L = vs.Layout(root)
    # 1. crash at S3 -> hwm/tmp.7.1 and pending/seg.7.1.<tx> remain
    st = start(root, ka, fs=CrashAtS3())
    with pytest.raises(vs.ClockStateUnavailable) as e1:
        st.commit([{"r": 1}], 100)
    st.close()
    print("\ncommit#1:", e1.value.code, e1.value.detail)
    assert os.path.exists(L.tmp_name(7, 1))
    show("after crash at S3", root)
    # 2. pre-create the quarantine destination with the same name
    qdst = os.path.join(L.quarantine, "hwm.tmp.7.1")
    with open(qdst, "wb") as f:
        f.write(b"PRE-EXISTING")
    show("before restart#1", root)
    # 3./4. restart
    srv = vs.VServer(lambda: start(root, ka))
    state1 = srv.start()
    print("restart#1 state:", state1, "log:", srv.store.log if srv.store else None)
    show("after restart#1", root)
    assert open(qdst, "rb").read() == b"PRE-EXISTING"          # no overwrite
    # 5./6. next commit through the request loop
    resp = srv.handle({"records": [{"r": 2}], "decision_time_ms": 200})
    print("commit after restart#1:", resp, "| server state:", srv.state, srv.diagnostic,
          "| fail_stopped:", srv.store.fail_stopped if srv.store else None, "| served:", srv.served)
    show("after commit attempt", root)
    srv.store.close()
    # 7. restart again
    srv2 = vs.VServer(lambda: start(root, ka))
    state2 = srv2.start()
    resp2 = srv2.handle({"records": [{"r": 3}], "decision_time_ms": 300})
    print("restart#2 state:", state2, "| commit:", resp2, "| diag:", srv2.diagnostic, "| served:", srv2.served)
    show("after restart#2 + commit", root)
    if srv2.store:
        srv2.store.close()
    # Observed-behaviour assertions (reproduction of audit F1):
    assert state1 == "SERVING"
    assert resp == vs.UNAVAILABLE and srv.served == 0
    assert state2 == "SERVING" and resp2 == vs.UNAVAILABLE and srv2.served == 0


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
        assert r["status"] == "OK", f"INV-Q violated: SERVING but commit -> {r}, diag={srv.diagnostic}"


# ------------------------------------------------------------------ C. F2
def _outcome(srv):
    try:
        ret = srv.start()
        return {"returned": ret, "exception": None, "state": srv.state, "diag": srv.diagnostic,
                "handle": srv.handle({"records": [], "decision_time_ms": 1}), "served": srv.served}
    except BaseException as exc:      # noqa: BLE001
        return {"returned": None, "exception": f"{type(exc).__name__}: {exc}", "state": srv.state,
                "diag": srv.diagnostic, "handle": srv.handle({"records": [], "decision_time_ms": 1}), "served": srv.served}


def test_F2a_listdir_permissionerror(root, ka):
    class BadList(vs.FsOps):
        def listdir(self, p):
            if p.endswith("committed"):
                raise PermissionError(errno.EACCES, "injected", p)
            return super().listdir(p)
    o = _outcome(vs.VServer(lambda: start(root, ka, fs=BadList())))
    print("\nF2a:", o)
    assert o["served"] == 0
    assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o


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
    assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o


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
    assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o


def test_F2c_flock_oserror_not_ewouldblock(root, ka, monkeypatch):
    def bad_flock(fd, op):
        raise OSError(errno.ENOLCK, "injected: no locks available")
    monkeypatch.setattr(vs.fcntl, "flock", bad_flock)
    o = _outcome(vs.VServer(lambda: start(root, ka)))
    monkeypatch.setattr(vs.fcntl, "flock", fcntl.flock)
    print("\nF2c:", o)
    assert o["served"] == 0
    assert o["exception"] is None and o["returned"] == "UNAVAILABLE", o


# ------------------------------------------------------------------ D. F3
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
    assert exc is None, f"{label}: exception escaped handle(): {exc}"
