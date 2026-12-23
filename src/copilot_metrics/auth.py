"""Find a GitHub token without ever storing or printing it."""
import os
import subprocess

ENV_VARS = ("COPILOT_METRICS_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")


def find_token(option=None):
    """Return a token from the option, the environment, or gh; None if there is none."""
    if option and option.strip():
        return option.strip()
    for name in ENV_VARS:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    try:
        result = subprocess.run(
            ["gh", "auth", "token", "--hostname", "github.com"],
            capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() or None if result.returncode == 0 else None
