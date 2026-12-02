# Adopted independent-review fixes

New regression tests were added before these fixes. On the old final implementation, all original 20 tests passed and all 9 new review regression groups failed.

- All versions: flush report/help/version output before success; closed stdout returns 2 without a shutdown traceback.

The hardlink preservation regression skips only if the OS sandbox denies hardlink creation; ordinary files and lexical aliases remain exercised. No production data is used.
