# Contributing

Thank you for helping. The most useful contribution is a new case: a command that exits 0
although the operation failed, with a script that shows it. This guide takes you from an idea to
a pull request. If you have done it once, a new case takes about 30 minutes.

You can also [propose a case](https://github.com/skowrxn/silentfails/issues/new?template=new-case.yml)
you have seen but cannot reproduce yet: give the command, the tool version, what you expected and
a link to the documentation or bug report. If a case is wrong or its detection pattern flags a
command that really worked, [report a problem](https://github.com/skowrxn/silentfails/issues/new?template=case-problem.yml).

## What makes a good case

- **It happens in practice.** Someone could hit it in a CI job or an AI agent session. Link the
  documentation, a bug report or a discussion that shows it.
- **It reproduces offline.** CI runs `reproduce.sh` in a container with `--network none`, as the
  user `nobody`, with 512 MB of memory and a 60 second limit. If a server is needed, start one
  locally inside the script, as `curl/http-error-without-fail` does.
- **It has a control.** A similar command that really works. The control proves that the check
  of the result is honest and that the detection pattern does not raise false alarms.
- **It has the right category.** Do not call documented behaviour a bug:
  - `bug`: the tool should have returned a non-zero code, and the maintainers agree or the
    documentation says so.
  - `documented-default`: the tool works as documented, and the default surprises people.
  - `shell-semantics`: the shell drops the exit code, not the tool.

Search the [case table](README.md#cases) first, so you do not add a duplicate.

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security
problem, see [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Walkthrough: from A to Z

This walkthrough shows how the existing case
[bash/pipeline-without-pipefail](cases/bash/pipeline-without-pipefail/case.yaml) was built. Open
its files next to this guide. For your own case, change the names and commands.

### 1. Set up

You need Git, Python 3.10 or newer and, for step 6, Docker.

```bash
git clone https://github.com/<your-user>/silentfails.git
cd silentfails
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
git switch -c add-bash-pipeline-without-pipefail
```

### 2. Pick an id

The id is `<tool>/<slug>`, in lowercase, with hyphens. The slug says what goes wrong in a few
words. The id is also the directory. Create the case from the template:

```bash
.venv/bin/python tools/cases.py new bash/pipeline-without-pipefail
```

This writes `case.yaml`, `reproduce.sh` and a `Dockerfile` into
`cases/bash/pipeline-without-pipefail/`. Each file has `TODO` placeholders. Steps 3 to 5 replace
them. Until every one is gone, `tools/cases.py validate` lists the file and line of each
placeholder that is left.

### 3. Write reproduce.sh

`reproduce.sh` takes one argument, `failure` or `control`. It works in a temporary directory,
runs the real command, and then prints three marker lines:

```text
[silentfails] exit=<exit code of the command>
[silentfails] operation=<ok or failed>
[silentfails] version=<tool and version>
```

`operation` must come from an independent check of the result, never from the exit code. Here
the script unpacks the backup and checks that it is not empty. The template has the same
structure, so you only fill in the setup, the command, the check and the version:

```bash
#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

case $mode in
  failure) ;;
  control) echo "create table users (id int);" > dump.sql ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

echo '$ cat dump.sql | gzip > backup.sql.gz'
LC_ALL=C bash -c 'cat dump.sql | gzip > backup.sql.gz' 2>&1
echo "[silentfails] exit=$?"
if [ -n "$(gzip -dc backup.sql.gz)" ]; then operation=ok; else operation=failed; fi
echo "[silentfails] operation=$operation"
echo "[silentfails] version=bash $BASH_VERSION"
```

Tips:

- Print the command (`echo '$ ...'`) and send its stderr to stdout (`2>&1`), so the evidence
  shows what a user would see.
- Set `LC_ALL=C` when the detection pattern matches an error message.
- The script itself must exit 0. A non-zero exit means the script is broken, not the tool.
- Keep the file mode at 644. It runs as `bash reproduce.sh`, not as an executable.
- If the image has no bash, write the script in POSIX `sh` and use `sh` in the `ENTRYPOINT`, as
  `openssl/s-client-continues-after-verify-error` does.

Run both modes on your machine:

```bash
bash cases/bash/pipeline-without-pipefail/reproduce.sh failure
bash cases/bash/pipeline-without-pipefail/reproduce.sh control
```

A case is valid when the failure run prints `exit=0` and `operation=failed`, and the control run
prints `exit=0` and `operation=ok`.

### 4. Write the Dockerfile

Use an image that already contains the tool, and pin it by digest so the case does not change
when the tag moves:

```dockerfile
FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09
COPY reproduce.sh /reproduce.sh
USER nobody
ENTRYPOINT ["bash", "/reproduce.sh"]
```

To find the digest of a tag:

```bash
docker pull ubuntu:24.04
docker inspect --format '{{index .RepoDigests 0}}' ubuntu:24.04
```

Avoid `apt-get install` in the Dockerfile, because it does not give a fixed version. If the tool
comes from another image, copy it in from a second, pinned stage, as
`jq/missing-key-prints-null` does.

### 5. Write case.yaml

Every field is described in [schema/case.schema.json](schema/case.schema.json). Replace the
placeholders in the generated `case.yaml`, and compare with the
[case.yaml](cases/bash/pipeline-without-pipefail/case.yaml) of this example. The fields that need
the most care:

- `title`: one line, at most 120 characters, without `|`.
- `command`, `expected`, `observed`: the command a user runs, what they expect and what really
  happens.
- `control`: the command that really works, and why.
- `detection`: either `method: output-regex` with a `pattern` that matches the failure output
  and does not match the control output, or `method: none` when the output looks the same in
  both runs. Always explain the limits in `notes`. A missed failure is better than a false alarm.
- `workaround`: how to make the failure visible, for example a flag or `set -o pipefail`.
- `sources`: `https://` links to the documentation or the bug report.
- `verification`: keep `status: unverified`, `date: null` and `version: null` from the template
  until step 6.

### 6. Record the evidence

Record the output in the pinned container:

```bash
.venv/bin/python tools/cases.py reproduce --docker --record bash/pipeline-without-pipefail
```

This writes `evidence/failure.txt` and `evidence/control.txt`, but only when both runs pass. Then
set `verification` to `status: verified`, today's date and the exact text of the `version` line
from the evidence:

```yaml
verification:
  status: verified
  date: 2026-12-26
  version: bash 5.2.21(1)-release
```

If you cannot run Docker, you can record on your machine with
`tools/cases.py reproduce --record <id>` and say so in the pull request. CI still runs the case
in the container, and the version in the container may differ from yours.

Never edit the evidence files by hand.

### 7. Check everything

```bash
.venv/bin/python -m unittest discover -s tests
.venv/bin/python tools/cases.py validate
.venv/bin/python tools/cases.py readme
```

`validate` checks the schema, the digest in the Dockerfile and the recorded evidence, including
that the detection pattern does not match the control. `readme` adds your case to the table in
README.md.

### 8. Open a pull request

```bash
git add cases/bash/pipeline-without-pipefail README.md
git commit -m "Add bash/pipeline-without-pipefail case"
git push -u origin add-bash-pipeline-without-pipefail
```

In the description, say where you have seen the problem, which source supports it and whether
you recorded the evidence in Docker. CI reproduces every case in its container. A maintainer
will review the category, the sources and the control.

## Other changes

Fixes to `tools/`, the schema or the documentation are welcome. Add or update a test in `tests/`
for every change in `tools/`, and run the three checks from step 7.

## License

By contributing you agree that your work is published under the [MIT License](LICENSE).
