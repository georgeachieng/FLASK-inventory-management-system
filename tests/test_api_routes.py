def test_get_inventory_returns_seeded_items(client):
    response = client.get("/inventory")
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["count"] == 2
    assert payload["items"][0]["product_name"] == "Organic Almond Milk"


def test_get_inventory_item_not_found(client):
    response = client.get("/inventory/999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "Inventory item not found."


def test_create_inventory_item(client):
    response = client.post(
        "/inventory",
        json={
            "product_name": "Granola Bars",
            "price": 3.25,
            "stock": 15,
            "category": "Snacks",
            "sync_from_api": False,
        },
    )
    payload = response.get_json()

    assert response.status_code == 201
    assert payload["id"] == 3
    assert payload["source"] == "manual"


def test_patch_inventory_item(client):
    response = client.patch("/inventory/1", json={"price": 5.49, "stock": 20})
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["price"] == 5.49
    assert payload["stock"] == 20


def test_delete_inventory_item(client):
    response = client.delete("/inventory/2")
    list_response = client.get("/inventory")

    assert response.status_code == 200
    assert response.get_json()["message"] == "Inventory item 2 deleted."
    assert list_response.get_json()["count"] == 1


def test_external_search_by_barcode(client, monkeypatch):
    monkeypatch.setattr(
        "app.fetch_openfoodfacts_by_barcode",
        lambda barcode: {"barcode": barcode, "product_name": "API Product", "source": "openfoodfacts"},
    )

    response = client.get("/inventory/external-search?barcode=12345")

    assert response.status_code == 200
    assert response.get_json()["product_name"] == "API Product"
