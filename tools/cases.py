#!/usr/bin/env python3
"""Validate, reproduce and list silentfails cases.

  cases.py new TOOL/SLUG             create a case from a template, then replace every TODO
  cases.py validate                  check every case against the schema and its evidence
  cases.py reproduce [ID...]         run reproduce.sh on this machine
  cases.py reproduce --docker [ID..] run it in the pinned container (no network)
  cases.py reproduce --record [ID..] also save the output under evidence/
  cases.py readme [--check]          regenerate (or check) the table in README.md
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
MODES = ("failure", "control")
MARK = "[silentfails] "
START, END = "<!-- cases:start -->", "<!-- cases:end -->"
TIMEOUT = 60
CASE_FILES = ("case.yaml", "reproduce.sh", "Dockerfile")
PLACEHOLDER = re.compile(r"\bTODO\b")

TEMPLATE_CASE = """\
id: {id}
title: TODO one line, what exits 0 and what goes wrong
tool: {tool}
category: TODO  # bug, documented-default or shell-semantics, see CONTRIBUTING.md
versions_affected: TODO
versions_fixed: null
platforms: [linux]
command: TODO the command a user runs
expected: TODO what the user expects
observed: >-
  TODO what really happens, and why the exit code is 0
control:
  command: TODO a similar command that really works
  description: TODO why it works, and that it also exits 0
detection:
  method: TODO  # output-regex with a pattern, or none
  pattern: 'TODO'  # remove this line if the method is none
  notes: >-
    TODO the limits of the pattern, or why the output cannot show the failure
workaround: >-
  TODO how to make the failure visible
sources:
  - https://TODO link to the documentation or the bug report
verification:
  status: unverified
  date: null
  version: null
"""

TEMPLATE_REPRODUCE = """\
#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

case $mode in
  failure) : TODO prepare the input that makes the operation fail ;;
  control) : TODO prepare the input that makes it really succeed ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

echo '$ TODO the command'
LC_ALL=C TODO the command 2>&1
echo "[silentfails] exit=$?"
# TODO check the result itself, never the exit code
if false; then operation=ok; else operation=failed; fi
echo "[silentfails] operation=$operation"
echo "[silentfails] version=TODO tool and version"
"""

TEMPLATE_DOCKERFILE = """\
# TODO an image that already contains the tool, pinned by digest (see CONTRIBUTING.md)
FROM TODO@sha256:TODO
COPY reproduce.sh /reproduce.sh
USER nobody
ENTRYPOINT ["bash", "/reproduce.sh"]
"""


class StringDateLoader(yaml.SafeLoader):
    """SafeLoader that keeps dates as strings, so the schema can check them."""


StringDateLoader.yaml_implicit_resolvers = {
    key: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def case_dirs(root):
    return sorted(p for p in (root / "cases").glob("*/*") if p.is_dir())


def load(directory):
    return yaml.load((directory / "case.yaml").read_text(), StringDateLoader)


def parse_run(text):
    """Split reproduce.sh output into marker fields and the command's own output."""
    fields, output = {}, []
    for line in text.splitlines():
        if line.startswith(MARK):
            key, _, value = line[len(MARK):].partition("=")
            fields[key] = value
        else:
            output.append(line)
    return fields, "\n".join(output)


def check_run(case, mode, text):
    """Return the reasons why this output does not demonstrate the case."""
    fields, output = parse_run(text)
    want = "failed" if mode == "failure" else "ok"
    errors = []
    if fields.get("exit") != "0":
        errors.append(f"{mode}: expected exit=0, got exit={fields.get('exit')}")
    if fields.get("operation") != want:
        errors.append(f"{mode}: expected operation={want}, got operation={fields.get('operation')}")
    if not fields.get("version"):
        errors.append(f"{mode}: no version reported")
    if case["detection"]["method"] == "output-regex":
        hit = re.search(case["detection"]["pattern"], output, re.MULTILINE) is not None
        if mode == "failure" and not hit:
            errors.append("failure: detection pattern does not match the output")
        if mode == "control" and hit:
            errors.append("control: detection pattern matches a successful run (false alarm)")
    return errors


def validate_case(directory, root, validator):
    case_id = directory.relative_to(root / "cases").as_posix()
    missing = [n for n in CASE_FILES if not (directory / n).is_file()]
    if missing:
        return [f"{case_id}: missing {name}" for name in missing]
    todos = [f"{name}:{number}: replace the TODO placeholder"
             for name in CASE_FILES
             for number, line in enumerate((directory / name).read_text().splitlines(), 1)
             if PLACEHOLDER.search(line)]
    if todos:
        return [f"{case_id}: {e}" for e in todos]
    try:
        case = load(directory)
    except yaml.YAMLError as exc:
        return [f"{case_id}: invalid YAML: {exc}"]
    errors = [f"{e.json_path}: {e.message}" for e in validator.iter_errors(case)]
    if errors:
        return [f"{case_id}: {e}" for e in errors]
    if case["id"] != case_id:
        errors.append(f"id is {case['id']!r}, but the directory is {case_id!r}")
    if case["detection"]["method"] == "output-regex":
        try:
            re.compile(case["detection"]["pattern"])
        except re.error as exc:
            return [f"{case_id}: invalid detection pattern: {exc}"]
    froms = re.findall(r"^FROM\s+(\S+)", (directory / "Dockerfile").read_text(), re.MULTILINE)
    if not froms or not all(re.search(r"@sha256:[0-9a-f]{64}$", image) for image in froms):
        errors.append("Dockerfile must pin every base image by @sha256 digest")
    if case["verification"]["status"] == "verified":
        for mode in MODES:
            path = directory / "evidence" / f"{mode}.txt"
            if not path.is_file():
                errors.append(f"verified, but evidence/{mode}.txt is missing")
                continue
            text = path.read_text()
            errors += [f"evidence/{e}" for e in check_run(case, mode, text)]
            if parse_run(text)[0].get("version") != case["verification"]["version"]:
                errors.append(f"evidence/{mode}.txt was recorded on a different version")
    return [f"{case_id}: {e}" for e in errors]


def validate(root):
    validator = Draft202012Validator(json.loads((root / "schema/case.schema.json").read_text()))
    return [e for d in case_dirs(root) for e in validate_case(d, root, validator)]


def run(cmd):
    try:
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {TIMEOUT}s\n"
    return done.returncode, done.stdout


def reproduce(directory, docker=False, record=False):
    case = load(directory)
    if docker:
        tag = "silentfails/" + case["id"].replace("/", "-")
        built = subprocess.run(["docker", "build", "-q", "-t", tag, str(directory)],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if built.returncode:
            return [f"docker build failed:\n{built.stdout}"], {}
        base = ["docker", "run", "--rm", "--network", "none", "--memory", "512m", "--cpus", "1",
                "--pids-limit", "128", "--cap-drop", "ALL", tag]
    else:
        base = ["bash", str(directory / "reproduce.sh")]
    errors, outputs = [], {}
    for mode in MODES:
        code, text = run(base + [mode])
        outputs[mode] = text
        if code:
            errors.append(f"{mode}: reproduce.sh itself exited {code}")
        errors += check_run(case, mode, text)
    if record and not errors:
        (directory / "evidence").mkdir(exist_ok=True)
        for mode, text in outputs.items():
            (directory / "evidence" / f"{mode}.txt").write_text(text)
    return errors, outputs


def new_case(root, case_id):
    """Create cases/<case_id> from the templates and return its directory."""
    schema = json.loads((root / "schema/case.schema.json").read_text())
    if not re.fullmatch(schema["properties"]["id"]["pattern"], case_id):
        raise ValueError(f"invalid id {case_id!r}: use tool/slug in lowercase, for example "
                         "bash/pipeline-without-pipefail")
    directory = root / "cases" / case_id
    if directory.exists():
        raise ValueError(f"cases/{case_id} already exists")
    directory.mkdir(parents=True)
    (directory / "case.yaml").write_text(TEMPLATE_CASE.format(id=case_id, tool=case_id.split("/")[0]))
    (directory / "reproduce.sh").write_text(TEMPLATE_REPRODUCE)
    (directory / "Dockerfile").write_text(TEMPLATE_DOCKERFILE)
    for name in CASE_FILES:
        (directory / name).chmod(0o644)
    return directory


def table(root):
    rows = ["| Case | What goes wrong | Category | Detectable from output | Status |",
            "| --- | --- | --- | --- | --- |"]
    cases = [load(d) for d in case_dirs(root)]
    for c in cases:
        seen = "yes" if c["detection"]["method"] == "output-regex" else "no"
        v = c["verification"]
        status = f"verified {v['date']}" if v["status"] == "verified" else "unverified"
        title = c["title"].replace("\\", "\\\\")  # Markdown would eat a single backslash
        rows.append(f"| [{c['id']}](cases/{c['id']}/case.yaml) | {title} | {c['category']} | {seen} | {status} |")
    verified = sum(c["verification"]["status"] == "verified" for c in cases)
    return f"{len(cases)} cases, {verified} verified.\n\n" + "\n".join(rows)


def render_readme(root):
    text = (root / "README.md").read_text()
    if text.count(START) != 1 or text.count(END) != 1:
        raise SystemExit(f"README.md must contain {START} and {END} exactly once")
    before, rest = text.split(START)
    after = rest.split(END)[1]
    return text, f"{before}{START}\n{table(root)}\n{END}{after}"


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("new").add_argument("id", metavar="TOOL/SLUG")
    sub.add_parser("validate")
    rep = sub.add_parser("reproduce")
    rep.add_argument("ids", nargs="*")
    rep.add_argument("--docker", action="store_true")
    rep.add_argument("--record", action="store_true")
    sub.add_parser("readme").add_argument("--check", action="store_true")
    args = parser.parse_args(argv)

    if args.action == "new":
        try:
            directory = new_case(root, args.id)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"created {directory.relative_to(root).as_posix()}/, now replace every TODO "
              "(tools/cases.py validate lists them)")
        return 0

    if args.action == "validate":
        errors = validate(root)
        print("\n".join(errors) if errors else f"{len(case_dirs(root))} cases valid")
        return 1 if errors else 0

    if args.action == "readme":
        old, new = render_readme(root)
        if args.check:
            if old != new:
                print("README.md is out of date, run: python3 tools/cases.py readme")
            return int(old != new)
        (root / "README.md").write_text(new)
        return 0

    known = {d.relative_to(root / "cases").as_posix(): d for d in case_dirs(root)}
    unknown = [i for i in args.ids if i not in known]
    if unknown:
        parser.error(f"unknown case: {', '.join(unknown)}")
    chosen = args.ids or list(known)
    if not chosen:
        parser.error("there are no cases to reproduce")
    failed = False
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = pool.map(lambda i: reproduce(known[i], args.docker, args.record), chosen)
        for case_id, (errors, outputs) in zip(chosen, results):
            print(f"{'FAIL' if errors else 'ok  '} {case_id}")
            if errors:
                failed = True
                print("\n".join("  " + e for e in errors))
                for mode, text in outputs.items():
                    print(f"  --- {mode}\n{text}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
