"""Collection names, independent of their ASCII storage paths."""

import pytest
from fastapi.testclient import TestClient

from tests.factories.protocols import MakeCollection

ROOT = "/api/v1/collections"


def test_distinct_sibling(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    first = make_collection("Дом", slug="model")
    result = client.post(ROOT, headers=auth_headers, json={"name": "Инструменты"})
    assert result.status_code == 201, result.text
    assert result.json()["path"] != first.path
    assert result.json()["name"] == "Инструменты"


def test_duplicate_suffix(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    make_collection("Инструменты", slug="model-2")
    result = client.post(ROOT, headers=auth_headers, json={"name": "Инструменты"})
    assert result.status_code == 409
    assert result.json()["detail"] == "collection_already_exists"


def test_reserved_path(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    old = make_collection("Дом", slug="model", trashed=True)
    result = client.post(ROOT, headers=auth_headers, json={"name": "Инструменты"})
    assert result.status_code == 201, result.text
    assert result.json()["id"] != old.id
    assert result.json()["path"] != old.path


def test_restore_suffix(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    old = make_collection("Инструменты", slug="model-2", trashed=True)
    result = client.post(ROOT, headers=auth_headers, json={"name": "Инструменты"})
    assert result.status_code == 201, result.text
    assert result.json()["id"] == old.id


@pytest.mark.parametrize("query", ["инстру", "Инструменты", "ИНСТР", "стру"])
def test_search_name(
    client: TestClient,
    auth_headers: dict[str, str],
    make_collection: MakeCollection,
    query: str,
) -> None:
    item = make_collection("Инструменты")
    result = client.get(ROOT + "/search", params={"q": query}, headers=auth_headers)
    assert result.status_code == 200
    assert [row["id"] for row in result.json()["items"]] == [item.id]


def test_literal_search(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    item = make_collection("Тест.[%_")
    make_collection("ТестABC", slug="other")
    result = client.get(
        ROOT + "/search", params={"q": "тест.[%_"}, headers=auth_headers
    )
    assert result.status_code == 200
    assert [row["id"] for row in result.json()["items"]] == [item.id]


def test_capture_name(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    item = make_collection("Инструменты")
    result = client.get(
        "/api/v1/inbox/capture-destinations", params={"q": "инст"}, headers=auth_headers
    )
    assert result.status_code == 200
    assert result.json() == [{"id": item.id, "label": "Инструменты"}]


def test_nested_path(
    client: TestClient, auth_headers: dict[str, str], make_collection: MakeCollection
) -> None:
    make_collection("Дом", slug="model")
    parent = make_collection("Инструменты", slug="model-2")
    result = client.post(ROOT, headers=auth_headers, json={"name": "Инструменты/Ключи"})
    assert result.status_code == 201, result.text
    assert result.json()["parent_id"] == parent.id
