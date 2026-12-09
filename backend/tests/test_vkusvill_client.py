"""The Vkusvill MCP client: JSON-RPC shape, headers, parsing and failures.

The network seam is ``opener``: the tests hand it a fake response, so no request leaves
the machine.  This is the same pattern as the importer page fetch
(``tests/test_importer_pages.py``).
"""

from __future__ import annotations

import json
import urllib.error

import pytest

from app.integrations import vkusvill


class FakeResponse:
    def __init__(self, body: dict | str) -> None:
        self._raw = json.dumps(body) if isinstance(body, dict) else body

    def read(self) -> bytes:
        return self._raw.encode("utf-8")


def _answer(text: str) -> dict:
    """A JSON-RPC answer whose tool content is ``text``."""
    return {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": text}]}}


SEARCH_ANSWER = _answer(
    json.dumps(
        {
            "ok": True,
            "data": {
                "items": [{"id": 36296, "name": "Молоко 2,5%, 900 мл", "price": {"current": 100}}]
            },
        }
    )
)
CART_ANSWER = _answer(
    json.dumps({"ok": True, "data": {"link": "https://vkusvill.ru/mobile?basket&share=1"}})
)


def _client(monkeypatch, response, requests: list | None = None):
    """Build a client whose opener returns ``response`` and records the request."""

    def opener(request, timeout):
        if requests is not None:
            requests.append((request, timeout))
        if isinstance(response, Exception):
            raise response
        return FakeResponse(response)

    return vkusvill.VkusvillClient("https://mcp.example/mcp", opener=opener)


@pytest.fixture(autouse=True)
def _clean_cache():
    vkusvill.clear_cache()
    yield
    vkusvill.clear_cache()


def test_search_sends_the_protocol_header_and_parses_the_items(monkeypatch):
    requests: list = []
    client = _client(monkeypatch, SEARCH_ANSWER, requests)

    items = client.search("молоко", limit=3)

    assert [item["id"] for item in items] == [36296]
    request, timeout = requests[0]
    assert request.get_header("Mcp-protocol-version") == "2024-11-05"
    assert timeout == 10
    payload = json.loads(request.data.decode())
    assert payload["method"] == "tools/call"
    assert payload["params"] == {
        "name": "vkusvill_products_search",
        "arguments": {"q": "молоко", "page": 1, "limit": 3, "sort": "popularity"},
    }


def test_the_search_is_cached(monkeypatch):
    """A repeated query is answered from the cache, the limit of the service is safe."""
    requests: list = []
    client = _client(monkeypatch, SEARCH_ANSWER, requests)

    client.search("молоко")
    client.search("молоко")

    assert len(requests) == 1
    vkusvill.clear_cache()
    client.search("молоко")
    assert len(requests) == 2


def test_cart_link_normalizes_the_products(monkeypatch):
    requests: list = []
    client = _client(monkeypatch, CART_ANSWER, requests)

    link = client.cart_link([{"id": 5, "q": 2}, {"id": None, "q": 1}, {"id": 6, "q": 0}])

    assert link == "https://vkusvill.ru/mobile?basket&share=1"
    payload = json.loads(requests[0][0].data.decode())
    assert payload["params"]["arguments"] == {"products": [{"id": 5, "q": 2.0}]}


def test_cart_link_rejects_an_empty_cart(monkeypatch):
    client = _client(monkeypatch, CART_ANSWER)
    with pytest.raises(vkusvill.VkusvillError):
        client.cart_link([])


def test_an_error_answer_becomes_a_client_error(monkeypatch):
    client = _client(monkeypatch, {"jsonrpc": "2.0", "error": {"code": -32000, "message": "boom"}})
    with pytest.raises(vkusvill.VkusvillError, match="boom"):
        client.search("молоко")


def test_a_non_json_answer_becomes_a_client_error(monkeypatch):
    client = _client(monkeypatch, "<html>not json</html>")
    with pytest.raises(vkusvill.VkusvillError):
        client.search("молоко")


def test_an_answer_without_text_becomes_a_client_error(monkeypatch):
    client = _client(monkeypatch, {"jsonrpc": "2.0", "result": {"content": []}})
    with pytest.raises(vkusvill.VkusvillError):
        client.search("молоко")


def test_a_network_error_becomes_a_client_error(monkeypatch):
    client = _client(monkeypatch, urllib.error.URLError("no network"))
    with pytest.raises(vkusvill.VkusvillError):
        client.search("молоко")


def test_an_answer_without_a_link_becomes_a_client_error(monkeypatch):
    client = _client(monkeypatch, _answer(json.dumps({"ok": True, "data": {}})))
    with pytest.raises(vkusvill.VkusvillError):
        client.cart_link([{"id": 5, "q": 1}])
