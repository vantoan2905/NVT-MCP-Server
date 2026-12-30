"""Configuration tests use isolated sources and never depend on a developer token."""

import pytest

from nvt_mcp import Settings
from nvt_mcp import settings as settings_module
from nvt_mcp.__main__ import main


def test_file_and_process_precedence(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "NVT_API_URL=https://api.test/\n"
        "NVT_MCP_TRANSPORT=streamable-http\n"
        "NVT_MCP_HOST=mcp.test\n"
        "NVT_MCP_PORT=9181\n"
        "NVT_API_TIMEOUT=8.5\n"
    )
    monkeypatch.setattr(settings_module, "ENV_FILE", env_file)
    for key in (
        "NVT_API_URL",
        "NVT_MCP_HOST",
        "NVT_MCP_TRANSPORT",
        "NVT_API_TIMEOUT",
        "NVT_MCP_PUBLIC_URL",
        "NVT_AUTH_SERVER_URL",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("NVT_MCP_PORT", "9090")
    monkeypatch.chdir(tmp_path.parent)
    settings = Settings()
    assert settings.api_url == settings.authorization_server_url == "https://api.test"
    assert settings.resource_url == "http://mcp.test:9090"
    assert settings.api_timeout == 8.5
    assert settings.is_http


def test_explicit_url_and_mapping_do_not_inherit_credentials(monkeypatch):
    monkeypatch.setenv("NVT_API_TOKEN", "local-token")
    assert Settings(api_url="https://other.test").api_token is None
    settings = Settings.from_env({"NVT_API_URL": "https://other.test"})
    assert settings.api_token is None
    assert settings.transport == "stdio"
    assert settings.port is None


def test_container_metadata_uses_public_addresses():
    settings = Settings.from_env(
        {
            "NVT_API_URL": "http://api.test/",
            "NVT_MCP_TRANSPORT": "streamable-http",
            "NVT_MCP_HOST": "0.0.0.0",
            "NVT_MCP_PORT": "9020",
            "NVT_MCP_PUBLIC_URL": "https://mcp.example.com/",
            "NVT_AUTH_SERVER_URL": "https://nvt.example.com/",
        }
    )
    assert settings.resource_url == "https://mcp.example.com"
    assert settings.authorization_server_url == "https://nvt.example.com"


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"NVT_API_URL": ""}, "NVT_API_URL"),
        ({"NVT_API_URL": "ftp://invalid"}, "NVT_API_URL"),
        ({"NVT_API_TIMEOUT": "nan"}, "NVT_API_TIMEOUT"),
        ({"NVT_API_TIMEOUT": "0"}, "NVT_API_TIMEOUT"),
        ({"NVT_MCP_TRANSPORT": "sse"}, "NVT_MCP_TRANSPORT"),
        ({"NVT_MCP_TRANSPORT": "streamable-http"}, "NVT_MCP_HOST"),
        ({"NVT_MCP_PORT": "wrong"}, "NVT_MCP_PORT"),
        ({"NVT_MCP_PORT": "65536"}, "NVT_MCP_PORT"),
        ({"NVT_MCP_PORT": "0"}, "NVT_MCP_PORT"),
        (
            {"NVT_MCP_HOST": "::", "NVT_MCP_PORT": "9141", "NVT_MCP_TRANSPORT": "streamable-http"},
            "NVT_MCP_PUBLIC_URL",
        ),
    ],
)
def test_invalid_settings_report_the_variable(overrides, message):
    with pytest.raises(ValueError, match=message):
        Settings.from_env({"NVT_API_URL": "https://api.test", **overrides})


def test_entry_point_reports_missing_api_url_and_stdio_token(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(settings_module, "ENV_FILE", tmp_path / "missing.env")
    for key in ("NVT_API_URL", "NVT_API_TOKEN", "NVT_MCP_PORT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("NVT_MCP_TRANSPORT", "stdio")
    assert main() == 2
    assert "NVT_API_URL" in capsys.readouterr().err
    monkeypatch.setenv("NVT_API_URL", "https://api.test")
    assert main() == 2
    assert "NVT_API_TOKEN" in capsys.readouterr().err
