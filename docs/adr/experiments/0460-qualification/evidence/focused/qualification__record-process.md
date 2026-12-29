The recorder is prepared for later use. It has not run E47 preflight, Git or any
other child command. It uses pinned CPython3.12.14 with `-IB`, `subprocess.Popen`
with a list argv, exclusive raw stdout/stderr files, `os.wait4` resource accounting
and a canonical `process.json`. The resource receipt contains actual `argv` and
integer `returncode` on completion, as required by `render_report.v6.py`.

Create a canonical project-JSON request outside the checkout, then invoke:

```text
/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB /Users/agrudin/ariadna/e47-implementation-20261229/qualification/record-process.py /ABSOLUTE/REQUEST.json ACTUAL_REQUEST_SHA256
```

Request fields are exactly:

```json
{
  "schema": "ariadna-e47-process-recording-request-v1",
  "kind": "publication-read",
  "cwd": "/Users/agrudin/dev/my/ariadna",
  "output": "/ABSOLUTE/NEW/EXTERNAL/DIRECTORY",
  "argv": ["/usr/bin/git", "-C", "/Users/agrudin/dev/my/ariadna", "rev-parse", "HEAD"]
}
```

`publication-read` accepts only `rev-parse HEAD`, `ls-remote [--heads] origin
refs/heads/dev`, or `show HEAD:docs/adr/experiments/0460-qualification.json`.
`native-preflight` accepts exactly the pinned Python `-IB -m
space_nav.research_e47.native_entry preflight OUTPUT REPO Q QSHA` command. Both
recorder output and preflight output must be fresh, separate external paths.
The Q must already exist and match its explicit digest. There is no `run`,
bootstrap, Git mutation, shell or generic command mode.

The completed directory retains `request.json`, `started.json`, `spawn.json`,
`stdout`, `stderr` and `process.json`; failures to spawn retain an error receipt
with `returncode:null`. Such a receipt cannot satisfy the renderer's success gate.
The wrapper prints descriptors of process/stdout/stderr bytes for the release
input. Use the native entry's separately produced preflight JSON as the renderer's
`native_preflight.receipt`, and recorder `process.json` as its process descriptor.

SIGINT/SIGTERM received by the recorder are forwarded to its one child and listed
in the receipt. Darwin wait4 RSS is recorded in bytes, with the raw value and unit
preserved; CPU/RSS is OS child accounting rather than a separately sampled sum of
a process tree. The recorder creates no claim or checkout file. Child behavior is
established by that child's own receipt, never inferred from the resource wrapper.

After Q exists, a concrete pinned launch plan may be prepared for user review
before approval. Setting confirmation to true and bootstrapping/launching the
scientific experiment remain reserved until the user's explicit reply.
