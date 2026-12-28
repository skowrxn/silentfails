<!-- Thank you. For a new case, see CONTRIBUTING.md. Delete the parts that do not apply. -->

## What this changes

<!-- For a new case: its id and one sentence on what silently fails. -->

## New case checklist

- [ ] I have seen this in practice: <!-- where, for example a CI job or an AI agent session -->
- [ ] `sources` link to documentation or a bug report that supports the category
- [ ] The control is a similar command that really works, and the detection pattern does not match it
- [ ] Evidence was recorded with `tools/cases.py reproduce --record`: in Docker / on my machine <!-- delete one -->
- [ ] `unittest`, `tools/cases.py validate` and `tools/cases.py readme --check` pass
- [ ] No secrets, tokens or private hostnames in the scripts or the evidence

## Other changes

- [ ] I added or updated a test in `tests/` for every change in `tools/`
