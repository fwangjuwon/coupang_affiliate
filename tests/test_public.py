import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.public_app import create_public_app
from app.services import topic_service
from app.services.topic_service import Pick


def _client() -> TestClient:
    return TestClient(create_public_app())


def test_public_app_exposes_nothing_but_the_saved_page():
    client = _client()

    assert "picks" in client.get("/api/public/topics").json()
    for path in ("/docs", "/openapi.json", "/agent/sessions", "/api/public/products?keyword=x"):
        assert client.get(path).status_code == 404
    for path in ("/content/generate", "/tools/deeplink", "/tools/search-products", "/agent/chat"):
        assert client.post(path, json={}).status_code in (404, 405)
    assert client.put("/api/topics", json={}).status_code in (404, 405)


def test_picks_must_use_a_partner_link_and_carry_no_price():
    pick = Pick(product_id="1", name="장난감", partner_url="https://link.coupang.com/a/x", group="고양이 장난감")

    assert "price" not in pick.model_dump()
    with pytest.raises(ValidationError):
        Pick(product_id="1", name="장난감", partner_url="https://example.com/x")


def test_page_falls_back_to_the_example_when_there_is_no_personal_file(monkeypatch, tmp_path):
    monkeypatch.setattr(topic_service, "TOPICS_PATH", tmp_path / "missing.json")

    page = topic_service.load_page()

    assert page.picks == []
    assert page.topics
