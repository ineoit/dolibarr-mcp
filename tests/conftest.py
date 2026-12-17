import pytest


@pytest.fixture(autouse=True)
def _default_http_token(monkeypatch):
    """Ensure MCP_HTTP_TOKEN is set so Config defaults to token mode without error."""
    monkeypatch.setenv("MCP_HTTP_TOKEN", "test-token")
