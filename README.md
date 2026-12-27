# silentfails

An open, reproducible database of commands that report success when they actually failed.

CI pipelines and AI agents trust exit code 0. Sometimes the command printed an error, saved an
error page or skipped the work, and still exited 0. Each case here has a script that shows the
failure, the recorded output, and a similar command that really works, so you can check the
claim yourself.

## Cases

<!-- cases:start -->
10 cases, 10 verified.

| Case | What goes wrong | Category | Detectable from output | Status |
| --- | --- | --- | --- | --- |
| [bash/errexit-ignored-in-or-list](cases/bash/errexit-ignored-in-or-list/case.yaml) | set -e is ignored inside a function whose exit status is tested, so it returns 0 after a failed step | shell-semantics | no | verified 2026-12-26 |
| [bash/local-masks-exit-status](cases/bash/local-masks-exit-status/case.yaml) | local var=$(cmd) hides the failure of cmd, even under set -euo pipefail | shell-semantics | yes | verified 2026-12-26 |
| [bash/pipeline-without-pipefail](cases/bash/pipeline-without-pipefail/case.yaml) | A pipeline exits 0 although its first command failed, leaving an empty backup | shell-semantics | yes | verified 2026-12-26 |
| [bash/wait-without-pid-ignores-failures](cases/bash/wait-without-pid-ignores-failures/case.yaml) | wait without arguments exits 0 although a background job failed, even under set -e | shell-semantics | no | verified 2026-12-26 |
| [curl/http-error-without-fail](cases/curl/http-error-without-fail/case.yaml) | curl saves an HTTP 404 or 500 error page as the download and exits 0 | documented-default | no | verified 2026-12-26 |
| [findutils/exec-semicolon-ignores-failure](cases/findutils/exec-semicolon-ignores-failure/case.yaml) | find -exec cmd {} \\; exits 0 although cmd failed for some files | documented-default | yes | verified 2026-12-26 |
| [git/submodule-update-skips-uninitialized](cases/git/submodule-update-skips-uninitialized/case.yaml) | git submodule update without --init skips submodules of a fresh clone, prints nothing and exits 0 | documented-default | no | verified 2026-12-27 |
| [jq/missing-key-prints-null](cases/jq/missing-key-prints-null/case.yaml) | jq prints null and exits 0 when the requested key is missing, so scripts carry on with the string "null" | documented-default | no | verified 2026-12-26 |
| [openssl/s-client-continues-after-verify-error](cases/openssl/s-client-continues-after-verify-error/case.yaml) | openssl s_client exits 0 when the server certificate fails verification, so a TLS check passes anyway | documented-default | yes | verified 2026-12-27 |
| [python/subprocess-run-without-check](cases/python/subprocess-run-without-check/case.yaml) | Python subprocess.run ignores a failing child process unless check=True, so the script exits 0 | documented-default | no | verified 2026-12-27 |
<!-- cases:end -->

Categories:

- **bug**: the tool should have returned a non-zero code.
- **documented-default**: the tool works as documented, and the default surprises people.
- **shell-semantics**: the shell drops the exit code, not the tool.

"Detectable from output" means that a pattern matches the failed run and does not match the
successful one. "Verified" means that the case was reproduced, with the output and exit code
saved under `evidence/`.

## Reproduce a case

You need Python 3.10 or newer. With Docker, the case runs in a pinned image without network access:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python tools/cases.py reproduce --docker curl/http-error-without-fail
```

Without `--docker` the script runs on your machine, with the versions you have installed. It
works in a temporary directory. Read `reproduce.sh` before you run it.

## What is in a case

```text
cases/<tool>/<slug>/
  case.yaml        description, detection pattern, workaround and sources
  reproduce.sh     takes "failure" or "control" and runs the real command
  Dockerfile       base image pinned by digest
  evidence/        output of both runs, recorded with --record
```

`reproduce.sh` prints the output of the command, followed by three lines:

```text
[silentfails] exit=0
[silentfails] operation=failed
[silentfails] version=curl 8.5.0
```

`operation` comes from an independent check, such as looking inside the archive that was
created. A case is accepted when the failure run has `exit=0` and `operation=failed`, and the
control run has `exit=0` and `operation=ok`. The fields of `case.yaml` are defined in
[schema/case.schema.json](schema/case.schema.json).

To add a case, follow the walkthrough in [CONTRIBUTING.md](CONTRIBUTING.md). Before you send a
change, run:

```bash
.venv/bin/python -m unittest discover -s tests
.venv/bin/python tools/cases.py validate
.venv/bin/python tools/cases.py readme
```

## Related projects

These solve neighbouring problems, and one of them may be what you need (checked in December 2026):

- [ci-truth-serum](https://github.com/AlexanderMattTurner/ci-truth-serum): pre-commit lints that
  read your workflows and scripts and find code that hides failures, such as a missing
  `pipefail`. It covers some of the same shell patterns. Use it to lint code you own.
- [done-for-real](https://github.com/aidenmh25-tech/done-for-real): a Claude Code skill and hook
  that checks the output of commands that exited 0, using its own list of tools.
- [falsegreen](https://github.com/vinicq/falsegreen) and
  [falsegreen-js](https://github.com/vinicq/falsegreen-js): find Python and JavaScript tests
  that pass without checking anything.
- [cli-agent-spec](https://github.com/cli-agent-spec/cli-agent-spec): a specification for people
  who write CLI tools that agents will use.
- [ShellCheck](https://www.shellcheck.net): finds several of the shell cases in your source code.

silentfails does not lint your code. It documents how specific tools and versions behave, with a
reproduction for each claim.

## License

[MIT](LICENSE)
