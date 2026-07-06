"""
Liveness ping used by execute_code to fail fast on a hung/busy kernel.

A hung kernel can't service the shell channel, so it never returns a kernel_info_reply — the ping
must give up within liveness_timeout instead of blocking the full exec timeout.
"""

import asyncio
import json

import pytest

from xlmcp.tools.jupyter.client import JupyterClient


def _reply(parent_id: str, msg_type: str = "kernel_info_reply") -> dict:
    return {"msg_type": msg_type, "parent_header": {"msg_id": parent_id}, "content": {}}


class _FakeWS:
    """Async ws stub: hands back queued messages, then simulates 'no data' via TimeoutError."""

    def __init__(self, messages: list[dict]):
        self._messages = list(messages)

    async def recv(self) -> str:
        if self._messages:
            return json.dumps(self._messages.pop(0))
        raise asyncio.TimeoutError  # - no more data → _await_reply keeps waiting until its deadline


def _client() -> JupyterClient:
    return JupyterClient()


def test_msg_builds_shell_envelope():
    m = _client()._msg("kernel_info_request")
    assert m["channel"] == "shell"
    assert m["header"]["msg_type"] == "kernel_info_request"
    assert m["header"]["msg_id"]  # non-empty, unique per call
    assert _client()._msg("kernel_info_request")["header"]["msg_id"] != m["header"]["msg_id"]


@pytest.mark.asyncio
async def test_await_reply_true_on_matching_reply():
    ws = _FakeWS([_reply("PID-1")])
    assert await _client()._await_reply(ws, "PID-1", "kernel_info_reply", timeout=1.0) is True


@pytest.mark.asyncio
async def test_await_reply_ignores_wrong_parent_then_matches():
    ws = _FakeWS([_reply("OTHER"), _reply("PID-1")])
    assert await _client()._await_reply(ws, "PID-1", "kernel_info_reply", timeout=1.0) is True


@pytest.mark.asyncio
async def test_await_reply_false_on_timeout():
    # - no matching reply ever arrives → must return False within ~timeout (hung-kernel case)
    ws = _FakeWS([])
    loop = asyncio.get_event_loop()
    t0 = loop.time()
    out = await _client()._await_reply(ws, "PID-1", "kernel_info_reply", timeout=0.3)
    assert out is False
    assert loop.time() - t0 < 2.0  # - bailed fast, not blocked
