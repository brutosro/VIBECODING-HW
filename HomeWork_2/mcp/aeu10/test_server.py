import pytest

import server


@pytest.mark.parametrize("domain", ["bruto.sk", "brutto.sk", "a-b.example.com"])
def test_valid_domain(domain):
    assert server._validate_domain(domain) == domain


@pytest.mark.parametrize("domain", ["bruto", "../etc", "bruto.sk; rm -rf /", "Bruto.SK", ""])
def test_invalid_domain(domain):
    with pytest.raises(ValueError):
        server._validate_domain(domain)


def test_check_site_rejects_http():
    with pytest.raises(ValueError):
        server.check_site("http://bruto.sk")


def test_ssh_command_uses_config(monkeypatch):
    monkeypatch.setenv("AEU10_HOST", "example.test")
    monkeypatch.setenv("AEU10_SSH_KEY", "/k")
    monkeypatch.delenv("AEU10_USER", raising=False)
    command = server._ssh_command("df -h")
    assert command[-2:] == ["root@example.test", "df -h"]
    assert ["-i", "/k"] == command[command.index("-i"):command.index("-i") + 2]


def test_missing_host_fails_fast(monkeypatch):
    monkeypatch.delenv("AEU10_HOST", raising=False)
    with pytest.raises(server.Aeu10Error, match="AEU10_HOST"):
        server._ssh_command("df -h")


def test_tail_log_caps_lines(monkeypatch):
    seen = []
    monkeypatch.setattr(server, "_remote", lambda cmd: seen.append(cmd) or "")
    server.tail_log("mail", 10_000)
    assert seen == ["tail -n 200 /var/log/mail.log"]


def test_deploy_status_rejects_non_repo(tmp_path):
    with pytest.raises(ValueError):
        server.deploy_status(str(tmp_path))
