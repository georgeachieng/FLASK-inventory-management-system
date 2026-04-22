from urllib import error

import pytest

from app import ExternalAPIError, fetch_openfoodfacts_by_barcode, fetch_openfoodfacts_by_name
from tests.helpers import MockHTTPResponse


def test_fetch_openfoodfacts_by_barcode_success(monkeypatch):
    payload = (
        b'{"status":1,"product":{"code":"12345","product_name":"Oat Milk","brands":"Oatly",'
        b'"ingredients_text":"Water, oats","categories":"Beverages"}}'
    )
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: MockHTTPResponse(payload))

    product = fetch_openfoodfacts_by_barcode("12345")

    assert product["barcode"] == "12345"
    assert product["product_name"] == "Oat Milk"


def test_fetch_openfoodfacts_by_name_raises_on_network_error(monkeypatch):
    def raise_url_error(*args, **kwargs):
        raise error.URLError("down")

    monkeypatch.setattr("urllib.request.urlopen", raise_url_error)

    with pytest.raises(ExternalAPIError):
        fetch_openfoodfacts_by_name("chips")
