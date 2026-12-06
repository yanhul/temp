# R5c v6 — Hash report (`R5c_v6_HASH_REPORT`)

SHA-256 via GNU `sha256sum`, run by this agent session in the Anthropic cloud container. Hashes prove byte integrity at the moment of computation only: not correctness, provenance or authenticity. No hash below was copied from an earlier report; every value is from the command output reproduced in this file.

## Status per file

| File (absolute path) | Bytes | SHA-256 | Status |
|---|---|---|---|
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC.md` | 38664 | `7bfb6dc04cc341e180f813f3c55738449a2ba84cfe9b3667d04d45bacc62ffa9` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md` | 69793 | `c07a37ceac7eb61828f903b9453e5242088d7b78198c3da0636f9c260d7e1983` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md` | 109023 | `ea75ea56116550204eacf2f9a24be43d3edf627571ffa046c294fe2219fda249` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md` | 124513 | `3de12763a18a5facf1e9ac65b8864eccf8e7e62c12de9a91b88ffc4693d5a93f` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md` | 160636 | `0ca65959fd8aff0495fa38be7c7cefb20e99b33be84232831fc4bbe618a1c9ec` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md` | 202156 | `a9cda267c42addae5ca66d10c7154dbba98b4581ca1a14e3aec917e6f0641533` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v5_DELIVERY_REPORT.md` | 2252 | `d36bbb263c3f195a2bca3e9a18bd9f9b9755d180ee6f3e1e94d243fe842963d7` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_AUDIT_REPORT.md` | 19501 | `853f8eb82a609a248c63f786dab4bec9debbd5a2bcc8aef96098fdbbd4c13dbf` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS` | 512 | `271ee3f872fe8f083e03d93749631438aae1d0c38a973408a30914e52ce72009` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v6` | 873 | `f4f9a3be5f721410fe317b53307fbc6483203f76c363cba76ff660c50369c3f0` | HASH_VERIFIED |
| `/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_HASH_REPORT.md` | — | HASH NOT AVAILABLE — NOT COMPUTED | HASH_NOT_AVAILABLE: a file cannot contain its own hash; compute it with `sha256sum` after delivery |

## v5 before / after this task

| Point | Command | Output |
|---|---|---|
| before editing (before v6 was created) | `sha256sum /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md` | `0ca65959fd8aff0495fa38be7c7cefb20e99b33be84232831fc4bbe618a1c9ec  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md` |
| after all v6 work | `sha256sum /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md` | `0ca65959fd8aff0495fa38be7c7cefb20e99b33be84232831fc4bbe618a1c9ec  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md` |

Result: identical → v5 unchanged (HASH_VERIFIED for both points). v5 and v6 are reported separately; this is not a claim that v6 is "verified against" v5.

## Raw command output

```
$ date -Iseconds
2026-12-05T22:07:37+07:00

$ sha256sum -c SHA256SUMS
R5c_L6_VERIFIER_ISOLATION_SPEC.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md: OK
R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md: OK
exit=0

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

$ stat -c '%n %s' <files>
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC.md 38664
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md 69793
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md 109023
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md 124513
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md 160636
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md 202156
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v5_DELIVERY_REPORT.md 2252
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_AUDIT_REPORT.md 19501
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS 512
/home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v6 873

$ sha256sum <absolute paths>
7bfb6dc04cc341e180f813f3c55738449a2ba84cfe9b3667d04d45bacc62ffa9  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC.md
c07a37ceac7eb61828f903b9453e5242088d7b78198c3da0636f9c260d7e1983  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v2.md
ea75ea56116550204eacf2f9a24be43d3edf627571ffa046c294fe2219fda249  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v3.md
3de12763a18a5facf1e9ac65b8864eccf8e7e62c12de9a91b88ffc4693d5a93f  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v4.md
0ca65959fd8aff0495fa38be7c7cefb20e99b33be84232831fc4bbe618a1c9ec  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v5.md
a9cda267c42addae5ca66d10c7154dbba98b4581ca1a14e3aec917e6f0641533  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_L6_VERIFIER_ISOLATION_SPEC_v6.md
d36bbb263c3f195a2bca3e9a18bd9f9b9755d180ee6f3e1e94d243fe842963d7  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v5_DELIVERY_REPORT.md
853f8eb82a609a248c63f786dab4bec9debbd5a2bcc8aef96098fdbbd4c13dbf  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/R5c_v6_AUDIT_REPORT.md
271ee3f872fe8f083e03d93749631438aae1d0c38a973408a30914e52ce72009  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS
f4f9a3be5f721410fe317b53307fbc6483203f76c363cba76ff660c50369c3f0  /home/claude/aios-security-evidence/20261205-r5c-verifier-isolation-spec/SHA256SUMS.v6
```
