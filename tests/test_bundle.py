"""Checks for the CodeDeploy bundle that need no AWS account."""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = sorted((ROOT / "scripts").glob("*.sh"))
PAGES = sorted(ROOT.glob("*.html"))
# Events that can run scripts in an in-place EC2 deployment.
EVENTS = {
    "ApplicationStop", "BeforeInstall", "AfterInstall",
    "ApplicationStart", "ValidateService",
}


def find_bash():
    """On Windows plain `bash` can be the WSL launcher, so look next to git."""
    git = shutil.which("git")
    if os.name == "nt" and git:
        for parent in Path(git).parents:
            if (parent / "bin" / "bash.exe").exists():
                return str(parent / "bin" / "bash.exe")
    return shutil.which("bash")


BASH = find_bash()
needs_bash = pytest.mark.skipif(BASH is None, reason="bash not found")


@pytest.fixture
def appspec():
    return yaml.safe_load((ROOT / "appspec.yml").read_text(encoding="utf-8"))


@pytest.fixture
def run_hook(tmp_path):
    """Run a hook with only stub commands on PATH; return (exit code, calls)."""
    def run(script, **stubs):
        log, bin_dir = tmp_path / "calls.log", tmp_path / "bin"
        bin_dir.mkdir()
        for name, body in stubs.items():
            stub = bin_dir / name
            stub.write_text(
                f'#!/bin/sh\necho "{name} $*" >> "$CALLS"\n{body}\n', newline="\n"
            )
            stub.chmod(0o755)
        # Set PATH inside bash: Git Bash prepends its own tools at startup.
        done = subprocess.run(
            [BASH, "-c", 'PATH=$PWD; . "$0"', (ROOT / "scripts" / script).as_posix()],
            cwd=bin_dir, env={**os.environ, "CALLS": log.as_posix()},
            capture_output=True, text=True, timeout=30,
        )
        calls = log.read_text().splitlines() if log.exists() else []
        return done.returncode, calls
    return run


def test_every_page_is_deployed(appspec):
    sources = {entry["source"].lstrip("/") for entry in appspec["files"]}
    assert sources == {page.name for page in PAGES}


def test_hooks_use_valid_events_and_existing_scripts(appspec):
    assert set(appspec["hooks"]) <= EVENTS
    used = {step["location"] for steps in appspec["hooks"].values() for step in steps}
    assert used == {f"scripts/{script.name}" for script in SCRIPTS}


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_scripts_have_unix_line_endings(script):
    assert b"\r" not in script.read_bytes()


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_local_links_resolve(page):
    links = re.findall(r'href="([^"#]+)"', page.read_text(encoding="utf-8"))
    missing = [x for x in links if "://" not in x and not (ROOT / x).exists()]
    assert missing == []


@needs_bash
def test_install_prefers_dnf(run_hook):
    assert run_hook("install_dependencies.sh", dnf="", yum="") == (0, ["dnf install -y httpd"])


@needs_bash
def test_install_falls_back_to_yum(run_hook):
    assert run_hook("install_dependencies.sh", yum="") == (0, ["yum install -y httpd"])


@needs_bash
def test_start_enables_apache(run_hook):
    assert run_hook("start_server.sh", systemctl="") == (0, ["systemctl enable --now httpd"])


@needs_bash
def test_stop_does_nothing_when_apache_is_down(run_hook):
    code, calls = run_hook("stop_server.sh", systemctl="exit 3")
    assert (code, calls) == (0, ["systemctl is-active --quiet httpd"])


@needs_bash
def test_stop_stops_running_apache(run_hook):
    code, calls = run_hook("stop_server.sh", systemctl="exit 0")
    assert (code, calls[-1]) == (0, "systemctl stop httpd")


@needs_bash
@pytest.mark.parametrize("curl_exit", [0, 22])
def test_validate_reports_curl_result(run_hook, curl_exit):
    code, _ = run_hook("validate_service.sh", curl=f"exit {curl_exit}")
    assert code == curl_exit
