Read-only interpreter alias review (no test execution)

The canonical183 production source map remains9e7a49634a9579ddd48964212347bf720bf416a3f61ca257fba26f50763d394c. Conda bin/python is a symlink to the regular bin/python3.12.

process_fixture records an unresolved sys.executable descriptor and is rejected by parent_check.safe. This affects every E47Parent-based fixture, including persisted coverage and terminal routes, before cold execution. The positive model-validation route uses PersistentEndpoints and a resolved owner.runtime executable, so it has no equivalent parent-fixture dependency. Historical frozen-first and hash-only runtime subprocesses also do not exercise this same gate. These scope predictions were not rerun.

A descriptor-only resolve is insufficient: parent_check.argv retains the alias while validate requires argv[0] to equal the pinned executable path. Production produce has the same problem, after stdout/stderr preservation but before process.json publication; structured returncode, argv and resource metadata can be missing. Required Make lanes hard-code python and expose no PYTHON variable override.

Do not relax path safety or custody checks. No code was edited and no tests, native work, claims or cancellation were run. Full qualification remains pending. Exact reviewed bytes, line references, filesystem observation and prior direct-python evidence are pinned in review.json.
