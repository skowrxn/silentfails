# Security policy

## What counts as a security problem here

silentfails is a collection of scripts that run real commands. The things that can hurt someone are:

- a case whose `reproduce.sh` or `Dockerfile` does more than it says: reads files outside its
  temporary directory, reaches the network, or deletes or changes data on the machine;
- a way for a pull request to get write access or secrets in CI;
- a flaw in `tools/cases.py` that lets a case escape the temporary directory or the container;
- a detection pattern that hides a real failure in a security tool (for example, a TLS or
  signature check) in a way that could make a user trust a failed check.

A case that is wrong, flaky or raises a false alarm is not a security problem. Please
[report it as a case problem](https://github.com/skowrxn/silentfails/issues/new?template=case-problem.yml).

## How to report

Please do not open a public issue with the details.

1. Use GitHub's private reporting: the **Security** tab of this repository, then
   **Report a vulnerability**.
2. If that button is not there, open an issue titled "Security contact request" without any
   details. The maintainer will reply with a private way to send them.

Include the affected file or case, the steps to reproduce and what an attacker gains. You can
expect a first answer within 7 days. Only the latest `main` is supported; there are no releases.

## Running cases safely

- `tools/cases.py reproduce` without `--docker` runs `reproduce.sh` **on your machine**, as your
  user. Read the script first, as you would any shell script from the internet.
- `tools/cases.py reproduce --docker` runs it in its pinned image with `--network none`, as the
  user `nobody`, with 512 MB of memory, one CPU and a time limit. Building the image still runs
  the `Dockerfile` with network access.
- CI runs on `pull_request` with a read-only token, no secrets and `persist-credentials: false`.
  Pull requests from forks never get write access.
