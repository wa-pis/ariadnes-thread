Prospective ids-only patch for tests/test_r1_oem_reader.py. It adds seven stable short IDs to test_file_limits_and_truncation only; payload expressions, expected data, cases, order and assertions remain unchanged.

The exact path is absent at fix/ci-performance commit0d3188bf856f3417eab2eda3fd959ca38db1fc0c; the raw Git read is preserved. The entire module AST equals the original after removing only the new ids keyword, and the original parameter-matrix source text is identical. Both referenced fixture/expected-data files match the actual CI759-head snapshot. No project/test import or test execution occurred.

This external patch is not applied and is not part of current0466/Q/CI/preflight or active science. It makes no measured speedup or job-duration claim.
