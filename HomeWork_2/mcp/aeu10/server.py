"""Read-only MCP server for the aeu10 web hosting (VPS Centrum).

Every remote command comes from a fixed allowlist, so the agent can inspect
production but never change it. Deploys still go through `git push`.
"""

import os
import re
import shlex
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

HOSTING_ROOT = "/www/hosting"
LOG_FILES = {
    "nginx_error": "/var/log/nginx/error.log",
    "nginx_access": "/var/log/nginx/access.log",
    "apache_error": "/var/log/apache2/error.log",
    "mail": "/var/log/mail.log",
}
MAX_LOG_LINES = 200
DOMAIN_PATTERN = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$")
COMMAND_TIMEOUT_S = 30
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False)

mcp = MCPServer("aeu10", instructions="Read-only view of the aeu10 hosting: sites, logs, disk, deploy state.")


class Aeu10Error(RuntimeError):
    """A command on aeu10 or a local git call failed."""


def _required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise Aeu10Error(f"Environment variable {name} is not set")
    return value


def _ssh_command(remote_command: str) -> list[str]:
    command = ["ssh", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes"]
    if key := os.environ.get("AEU10_SSH_KEY"):
        command += ["-i", key]
    if known_hosts := os.environ.get("AEU10_KNOWN_HOSTS"):
        command += ["-o", f"UserKnownHostsFile={known_hosts}"]
    target = f"{os.environ.get('AEU10_USER', 'root')}@{_required_env('AEU10_HOST')}"
    return command + [target, remote_command]


def _run(command: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=COMMAND_TIMEOUT_S)
    if result.returncode != 0:
        raise Aeu10Error(f"{command[0]} exited with {result.returncode}: {result.stderr.strip()}")
    return result.stdout


def _remote(remote_command: str) -> str:
    return _run(_ssh_command(remote_command))


def _validate_domain(domain: str) -> str:
    if not DOMAIN_PATTERN.fullmatch(domain):
        raise ValueError(f"Invalid domain: {domain!r}")
    return domain


@mcp.tool(annotations=READ_ONLY)
def list_sites(domain: str = "bruto.sk") -> list[str]:
    """List site folders of a hosting domain; each folder is a live subdomain (wildcard vhost)."""
    path = f"{HOSTING_ROOT}/{_validate_domain(domain)}"
    return _remote(f"ls -1 {shlex.quote(path)}").split()


@mcp.tool(annotations=READ_ONLY)
def check_site(url: str) -> dict[str, str | int]:
    """HEAD request to an https URL: status, final URL and caching headers."""
    if not url.startswith("https://"):
        raise ValueError("Only https:// URLs are allowed")
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "aeu10-mcp"})
    try:
        with urllib.request.urlopen(request, timeout=COMMAND_TIMEOUT_S) as response:
            status, final_url, headers = response.status, response.url, response.headers
    except urllib.error.HTTPError as error:
        status, final_url, headers = error.code, url, error.headers
    wanted = ("server", "cache-control", "expires", "last-modified", "x-robots-tag")
    return {"status": status, "url": final_url} | {h: headers[h] for h in wanted if headers.get(h)}


@mcp.tool(annotations=READ_ONLY)
def tail_log(log: Literal["nginx_error", "nginx_access", "apache_error", "mail"], lines: int = 50) -> str:
    """Last lines of a server log (max 200)."""
    count = max(1, min(lines, MAX_LOG_LINES))
    return _remote(f"tail -n {count} {LOG_FILES[log]}")


@mcp.tool(annotations=READ_ONLY)
def disk_usage() -> str:
    """Free space on the hosting and backup filesystems."""
    return _remote(f"df -h {HOSTING_ROOT} /root")


@mcp.tool(annotations=READ_ONLY)
def deploy_status(repo_path: str) -> str:
    """Local repo vs. origin/master: uncommitted files, unpushed and unpulled commits."""
    repo = Path(repo_path).expanduser().resolve()
    if not (repo / ".git").is_dir():
        raise ValueError(f"Not a git repository: {repo}")
    _run(["git", "fetch", "--quiet", "origin", "master"], cwd=repo)
    sections = {
        "remote": ["git", "remote", "get-url", "origin"],
        "uncommitted": ["git", "status", "--short"],
        "unpushed": ["git", "log", "--oneline", "origin/master..HEAD"],
        "unpulled": ["git", "log", "--oneline", "HEAD..origin/master"],
        "last_deployed": ["git", "log", "-3", "--format=%h %ci %s", "origin/master"],
    }
    return "\n".join(f"## {name}\n{_run(cmd, cwd=repo).strip() or '-'}" for name, cmd in sections.items())


if __name__ == "__main__":
    mcp.run()
