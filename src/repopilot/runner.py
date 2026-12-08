import os
import subprocess
import sys


def run_tests(repo_path, tests_path):
    """Run pytest on tests_path, using repo_path as the code under test.

    Returns (passed, output): passed is True when every test passed,
    output is everything pytest printed.
    """
    # Copy the shell's variables, but point PYTHONPATH at the repo to test.
    # This way the choice never depends on what the shell happened to have set.
    env = {**os.environ, "PYTHONPATH": repo_path}

    result = subprocess.run(
        [sys.executable, "-m", "pytest", tests_path, "-q"],
        capture_output=True,
        text=True,
        env=env,
    )

    passed = result.returncode == 0
    output = result.stdout + result.stderr
    return passed, output
