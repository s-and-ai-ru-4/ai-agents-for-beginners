"""Evidence runner for R17-T043. Run from the repository root:

    python3 work/R17-T043/run_checks.py

Writes into work/R17-T043/:
  versions.txt        Python / platform versions
  demo_output.txt     fixture inputs with expected vs actual (example.py)
  test_output.txt     verbose unittest output
  mutation_output.txt test output after a deliberately wrong result is injected
  results.md          summary

Exit status is non-zero if the demo reports a mismatch, the test run fails or
reports zero tests, or the deliberately wrong result is NOT caught.
"""

import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

TASK = "R17-T043"
LAB = "03-agentic-design-patterns/applied-labs/r17-t043"
# Deliberate wrong result: (text in example.py, replacement). The tests must fail.
MUTATION = ('("help", "support"),\n    ("calculate", "calculator"),', '("calculate", "calculator"),\n    ("help", "support"),')

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "work", TASK)


def sh(args, cwd):
    """Run a command in a fresh process; return (exit code, combined output)."""
    proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def save(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(text)


def tests_ran(output):
    match = re.search(r"Ran (\d+) tests?", output)
    return int(match.group(1)) if match else 0


def main():
    os.makedirs(OUT, exist_ok=True)
    versions = (
        f"python: {sys.version.split()[0]}\n"
        f"implementation: {platform.python_implementation()}\n"
        f"platform: {platform.platform()}\n"
        f"test framework: unittest (standard library)\n"
        f"third-party packages: none\n"
    )
    save("versions.txt", versions)

    demo_rc, demo = sh([sys.executable, os.path.join(LAB, "example.py")], ROOT)
    save("demo_output.txt", demo)

    discover = [sys.executable, "-m", "unittest", "discover", "-v", "-s", LAB, "-p", "test_*.py"]
    test_rc, tests = sh(discover, ROOT)
    save("test_output.txt", tests)
    count = tests_ran(tests)

    # Inject the wrong result into a throwaway copy; the tests must now fail.
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, "lab")
        shutil.copytree(os.path.join(ROOT, LAB), copy,
                        ignore=shutil.ignore_patterns("__pycache__"))
        path = os.path.join(copy, "example.py")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        if MUTATION[0] not in source:
            mut_rc, mutated = -1, f"mutation target not found: {MUTATION[0]!r}"
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(source.replace(MUTATION[0], MUTATION[1], 1))
            mut_rc, mutated = sh([sys.executable, "-m", "unittest", "discover",
                                  "-s", copy, "-p", "test_*.py"], tmp)
    save("mutation_output.txt", f"mutation: {MUTATION[0]!r} -> {MUTATION[1]!r}\n\n{mutated}")

    checks = [
        ("demo: expected equals actual for every fixture", demo_rc == 0),
        (f"unittest exit code 0 (got {test_rc})", test_rc == 0),
        (f"unittest ran a nonzero number of tests (ran {count})", count > 0),
        (f"deliberately wrong result makes tests fail (exit {mut_rc})", mut_rc not in (0, -1)),
    ]
    ok = all(passed for _, passed in checks)
    lines = [f"# {TASK} evidence", "", f"Lab: `{LAB}`", "",
             "Command: `python3 -m unittest discover -s " + LAB + ' -p "test_*.py"`', "",
             "| check | result |", "|---|---|"]
    lines += [f"| {name} | {'PASS' if passed else 'FAIL'} |" for name, passed in checks]
    lines += ["", "## Versions", "```", versions.strip(), "```",
              "", "## Inputs, expected vs actual", "```", demo.strip(), "```",
              "", f"Overall: {'PASS' if ok else 'FAIL'}", ""]
    save("results.md", "\n".join(lines))
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
