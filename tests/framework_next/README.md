# Distribution and source-loader tests

Use the repository-owned [test entrypoint](../readme.md):

```powershell
python -I -B tests/run.py --suite distribution
python -I -B tests/run.py --suite loader
python -I -B tests/run.py --suite platform
```

`distribution` reads declared sources in place and checks metadata, references,
selection, adapter projection, version grammar and small maintenance records.
It does not assemble a candidate or install a target. Test names describe behavior
and apply to the current source; no suite is tied to an RC release number.

`loader` uses tiny synthetic source modules and real Python import/cache machinery.
It needs isolated Python (`-I -B`); path admission is simulated in these unit tests.
`platform` exercises Windows API return values through simulations and requires a
Windows Python host. Neither optional suite establishes native installation,
volume safety, interruption or recovery acceptance. A missing prerequisite fails
the selected run; it is not silently skipped.

The old runner, complete candidate/install/scan-budget fixtures, public-family
trial drivers and Git linked-worktree PR tests were retired under Issue #425.
The retained `support.py` creates only owned small temporary fixtures and cleans
their exact verified roots. It does not create Git repositories or repeatedly
scan fixtures for accounting. Pure data cases do not use it.

Historical [P7 results](../../.dev/workflows/2026-09-23-source-contract-checks/p7-verification-report.md)
remain evidence for their recorded source commits. Their commands, budgets and
coverage are not the current test interface. Future native/downstream tests must
be selected from actual use cases; the retired trials are not replaced by a
claim that unit tests prove installation or agent behavior.

## Reproducing registry path costs (#697)

Use a fresh, empty scratch directory on a verified volume permitted by the
host policy. For high-I/O work on a RAM disk, confirm the mount and space
first. Set `TMP`, `TEMP` and `TMPDIR` to that directory for the test process
and its children. Keep caches and logs outside the measured directory on
the approved volume. Stop if Python selects another location.

From the repository root with the test dependencies available, save this
probe outside the measured directory and run it with
`python -I -B <probe.py> <absolute-scratch-path>`. It uses the actual registry
case and reports wall and process CPU seconds per invocation. Repeated
tracebacks go to stderr when an invocation takes more than 15 seconds.

```python
import faulthandler, sys, tempfile, time, unittest
from pathlib import Path

root = Path(sys.argv[1])
if not root.is_absolute() or not root.is_dir():
    raise SystemExit("Expected an existing absolute scratch directory")
if root != Path(tempfile.gettempdir()) or any(root.iterdir()):
    raise SystemExit("Expected the designated empty scratch directory")
sys.path.insert(0, str(Path.cwd() / "tests/framework_next"))
from test_subagent_registry import RegistryTests

case = "test_compare_preserves_missing_base_partial_coverage_and_missing_members"
for width in (0, 512, 4096, 0):
    with tempfile.TemporaryDirectory(dir=root) as parent:
        for i in range(width):
            (Path(parent) / f"unrelated{i:04d}").touch(exist_ok=False)
        tempfile.tempdir = parent
        try:
            for _ in range(3):
                result = unittest.TestResult()
                faulthandler.dump_traceback_later(15, repeat=True)
                wall, cpu = time.perf_counter(), time.process_time()
                RegistryTests(case).run(result)
                wall, cpu = time.perf_counter() - wall, time.process_time() - cpu
                faulthandler.cancel_dump_traceback_later()
                if result.testsRun != 1 or not result.wasSuccessful() or result.skipped:
                    raise SystemExit(str((result.errors, result.failures, result.skipped)))
                print(width, wall, cpu, flush=True)
        finally:
            tempfile.tempdir = str(root)
```

Compare medians by width on the same interpreter, volume and fixture
depth. Keep the restored empty measurement separate. To count directory
enumerations, observe the `os.scandir` and `os.listdir` audit events for
the measured parent in both runs. A faster name comparison can still
require a complete fresh scan. Report counts separately from time.
