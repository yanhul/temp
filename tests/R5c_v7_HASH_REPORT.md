# R5c v7 — Hash report

SHA-256 (GNU `sha256sum`) computed in this session from the actual files. Integrity at computation time only; **not** authenticity or correctness. `R5c_v7_HASH_REPORT.md` itself: HASH NOT AVAILABLE — NOT COMPUTED (a file cannot contain its own hash).

v6 set before vs after: compare the two blocks below (identical = v6 unchanged).

```
$ date -Iseconds
2026-12-06T08:24:37+07:00

$ sha256sum (v6 set, before editing)
a9cda267c42addae5ca66d10c7154dbba98b4581ca1a14e3aec917e6f0641533  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md
853f8eb82a609a248c63f786dab4bec9debbd5a2bcc8aef96098fdbbd4c13dbf  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_AUDIT_REPORT.md
a4fe73fb511342edea9d20635175ee2fdb398af1557241b0ba9a8c36cadcdbd4  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_HASH_REPORT.md
f4f9a3be5f721410fe317b53307fbc6483203f76c363cba76ff660c50369c3f0  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v6

$ sha256sum (v6 set, after all v7 work)
a9cda267c42addae5ca66d10c7154dbba98b4581ca1a14e3aec917e6f0641533  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md
853f8eb82a609a248c63f786dab4bec9debbd5a2bcc8aef96098fdbbd4c13dbf  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_AUDIT_REPORT.md
a4fe73fb511342edea9d20635175ee2fdb398af1557241b0ba9a8c36cadcdbd4  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_HASH_REPORT.md
f4f9a3be5f721410fe317b53307fbc6483203f76c363cba76ff660c50369c3f0  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v6

$ sha256sum -c SHA256SUMS.v6
R5c_L6_VERIFIER_ISOLATION_SPEC.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md: OK
R5c_v5_DELIVERY_REPORT.md: OK
R5c_v6_AUDIT_REPORT.md: OK
SHA256SUMS: OK
exit=0

$ sha256sum -c SHA256SUMS.v7
R5c_L6_VERIFIER_ISOLATION_SPEC.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v7.md: OK
R5c_v5_DELIVERY_REPORT.md: OK
R5c_v6_AUDIT_REPORT.md: OK
R5c_v6_HASH_REPORT.md: OK
SHA256SUMS: OK
SHA256SUMS.v6: OK
R5c_v7_AUDIT_REPORT.md: OK
exit=0

$ stat -c '%n %s' v7 outputs
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v7.md 226914
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v7_AUDIT_REPORT.md 6057
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v7 1233

$ sha256sum v7 outputs
d24c6a20efbe1b61d61a546b1b54131db4bb6e51cbb41e05796e50a59b827e22  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v7.md
e0615f7eb45cd9102765bf99bc4c0da62c203b2f34bbc9cbdc12b3c71d4a7444  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v7_AUDIT_REPORT.md
4bed83ccb3741931137a75617729afe4aec463235002f19ca38c6cccb3bc69cd  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v7
```
