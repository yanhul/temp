# Change manifest: f5-v3-harness v1 to v2

Verdict: **BLOCKED**. No AIOS or evidence-repository file was changed.

- v1 ZIP: `9e9a997b9e1754e58833b412d08404dd6a41b44e71cc4873a855849f7b5db820`
- v2 ZIP: `a5b4cb91405678aeab0f6d83e79ab38922b8fb31e14ddb85f81340c190a5f3dd`

| File | Change | Requirement | v1 SHA-256 | v2 SHA-256 |
|---|---|---|---|---|
| .github/workflows/pr199-f5-v3-cross-platform.yml | modified | 5, 6, 8: bootstrap evidence first, step outcomes, upload always, artifact-report job | 35067f437121f5a755d126be001e95555680bbf9009173ffb5274b4de7981f1a | 08f0558d73c00068ee8ebb8adcaca4a6a1ac11077be6a1279c9bf15e39933053 |
| f5-v3-harness/README.md | added | 10: usage and limitations | - | 6c6891a06500153f72d1c53b01a4c2fdec72252baad0743e2e9ee2e8d8fbaa3e |
| f5-v3-harness/ci-lock.txt | unchanged | 6: kept | 12fa4aa726ac8ac6a41e34ece70a680c07d2031c0b4bc72ed585729a048212e4 | 12fa4aa726ac8ac6a41e34ece70a680c07d2031c0b4bc72ed585729a048212e4 |
| f5-v3-harness/conftest.py | added | 2: isolates the test process, records git_safe subprocess env | - | f6912cf6f6beca713dceac6fa3b3a6898f672d6dac8092c78fa73f6ca4c3077d |
| f5-v3-harness/f5_evidence.py | modified | 2, 3, 5, 7, 8: isolated env, exact paths, result.json from the start, UNKNOWN status, tree rechecked after tests | f468ae44f075a05030b73e4e0ac0729c4c7a3c16f4063553f79b57db797d3375 | 4ef3aa08d3f6d28ef6ef936c557452ff8caeed5c6fdfd846945ad04e76a3ea51 |
| f5-v3-harness/harness_lib.py | added | 2, 3, 4: environment policy, porcelain -z parser, oracle, judge | - | 85dba86154baee9a88729eff5363510d5e77c4976c137bd41c14c38a64e8ba43 |
| f5-v3-harness/mutation/test_false_fix.py | added | 1: false-fix mutation and its control | - | be15031e64a9b8577eecfb18d838f8b6e647e8f6e5c29983c5aecce1acc99e05 |
| f5-v3-harness/product.py | added | 1: one call path into run_git | - | bc7ed637b8390fc647daeba82a73f8c74373688cf2c61723b7aa02c5bf30dad1 |
| f5-v3-harness/pytest.ini | added | 9: configuration | - | 9a9870a80dd399d48715fa24cb58624e8ca7ea6690cf817bb97f5bd18a7f9352 |
| f5-v3-harness/selftests/test_harness.py | added | 9: 35 tests of the harness | - | 30fafe8e2d4774856657747f38ff3f8bfc1c97fe8e123a31b7499023b261b83d |
| f5-v3-harness/tests/test_f5_staging_integrity.py | modified | 4, 7: approved modes, 5 mode tests, UNKNOWN instead of skip, staged blobs recorded in the race | 7246a83092958c1196ed1bbc071de1126ead561a2b4d26d301ed3053c3da7508 | 7b498bf2feacfcc9e012098a0b1d7ac5c5aae6499540b32b6db12654ee3cf0f4 |

Removed: none. Unchanged pins: baseline, bundle, patch and patched-tree hashes, action SHAs, three-OS matrix, Linux skip allowlist.
