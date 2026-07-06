"""
Kernel↔notebook resolution: normalised path matching + 0/1/many policy.

Guards the fix for the old exact-string compare that missed VS Code / relative session paths and
spawned a duplicate kernel on every connect.
"""

import json
from pathlib import Path

import pytest

from xlmcp.tools.jupyter import kernel as kernel_mod
from xlmcp.tools.jupyter.client import JupyterClient, _match_key


class TestMatchKey:
    def test_absolute_relative_and_stem_collapse_to_same_key(self):
        # - absolute, server-relative and bare basename of one notebook share a key
        k = _match_key("/home/quant0/projects/x/research/2.0 Price features.ipynb")
        assert k == "2.0 Price features.ipynb"
        assert _match_key("research/2.0 Price features.ipynb") == k
        assert _match_key("2.0 Price features.ipynb") == k

    def test_strips_vscode_jvsc_suffix(self):
        # - VS Code synthetic path -> canonical notebook name
        vs = "2.0 Price features-jvsc-d6d8ebc0-3a89-4604-8e50-36e9b0c20082.ipynb"
        assert _match_key(vs) == "2.0 Price features.ipynb"

    def test_different_notebooks_do_not_collide(self):
        assert _match_key("a/1.0 Initial.ipynb") != _match_key("b/2.0 Price features.ipynb")

    def test_jvsc_only_stripped_when_pattern_matches(self):
        # - a real notebook literally named without the hex tail is left alone
        assert _match_key("my-jvsc-notes.ipynb") == "my-jvsc-notes.ipynb"


def _mk_session(path: str, kernel_id: str | None, state: str = "idle") -> dict:
    k = {"id": kernel_id, "name": "python3", "execution_state": state} if kernel_id else {}
    return {"id": f"sess-{kernel_id}", "path": path, "kernel": k}


class _FakeClient:
    """Minimal stand-in exercising the real matching + policy without a live server."""

    def __init__(self, sessions: list[dict]):
        self._sessions = sessions

    async def list_sessions(self):
        return self._sessions

    def _to_jupyter_path(self, path):
        return JupyterClient._to_jupyter_path(self, path)  # reuse real logic

    # - bind the real matcher/attach helpers to the fake
    find_sessions_for_notebook = JupyterClient.find_sessions_for_notebook
    attach_url = JupyterClient.attach_url

    # - attach_url / _to_jupyter_path need config stubs
    class _Cfg:
        server_url = "http://h/user/q"
        api_token = "tok"
        notebook_dir = Path("/p")

    config = _Cfg()

    @property
    def base_url(self):
        return "http://h/user/q"


@pytest.mark.asyncio
async def test_single_match_reuses(monkeypatch):
    fake = _FakeClient([_mk_session("2.0 Price features-jvsc-abc123.ipynb", "K1")])
    monkeypatch.setattr(kernel_mod, "get_client", lambda: fake)
    out = json.loads(await kernel_mod.get_or_create_kernel_for_notebook("/p/2.0 Price features.ipynb"))
    assert out["status"] == "existing"
    assert out["kernel_id"] == "K1"
    assert out["attach_url"] == "http://h/user/q/?token=tok"


@pytest.mark.asyncio
async def test_multiple_matches_is_ambiguous(monkeypatch):
    fake = _FakeClient([
        _mk_session("2.0 Price features-jvsc-aaa.ipynb", "K1"),
        _mk_session("2.0 Price features-jvsc-bbb.ipynb", "K2"),
    ])
    monkeypatch.setattr(kernel_mod, "get_client", lambda: fake)
    out = json.loads(await kernel_mod.get_or_create_kernel_for_notebook("/p/2.0 Price features.ipynb"))
    assert out["status"] == "ambiguous"
    assert {c["kernel_id"] for c in out["candidates"]} == {"K1", "K2"}


@pytest.mark.asyncio
async def test_dead_sessions_ignored(monkeypatch):
    # - a matching session with no kernel id must not count as a match
    fake = _FakeClient([_mk_session("2.0 Price features-jvsc-aaa.ipynb", None)])
    monkeypatch.setattr(kernel_mod, "get_client", lambda: fake)
    matches = await fake.find_sessions_for_notebook("/p/2.0 Price features.ipynb")
    assert matches == []
