import copy
import json
from urllib import error, parse, request

from flask import Flask, jsonify, request as flask_request


PRODUCT_URL = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
SEARCH_URL = (
    "https://world.openfoodfacts.org/cgi/search.pl?"
    "search_terms={query}&search_simple=1&action=process&json=1&page_size=1"
)

INITIAL_INVENTORY = [
    {
        "id": 1,
        "barcode": "737628064502",
        "product_name": "Organic Almond Milk",
        "brands": "Silk",
        "ingredients_text": "Filtered water, almonds, cane sugar, sea salt, vitamins.",
        "category": "Beverages",
        "price": 4.99,
        "stock": 18,
        "source": "mock_openfoodfacts",
    },
    {
        "id": 2,
        "barcode": "3017620422003",
        "product_name": "Hazelnut Cocoa Spread",
        "brands": "Ferrero",
        "ingredients_text": "Sugar, palm oil, hazelnuts, cocoa, skim milk powder.",
        "category": "Pantry",
        "price": 6.49,
        "stock": 10,
        "source": "mock_openfoodfacts",
    },
]

inventory_data = copy.deepcopy(INITIAL_INVENTORY)


class ExternalAPIError(Exception):
    pass


def reset_inventory():
    inventory_data.clear()
    inventory_data.extend(copy.deepcopy(INITIAL_INVENTORY))


def fetch_json(url: str) -> dict:
    req = request.Request(url, headers={"User-Agent": "inventory-app", "Accept": "application/json"})
    try:
        with request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except (error.URLError, json.JSONDecodeError) as exc:
        raise ExternalAPIError("Unable to reach OpenFoodFacts.") from exc


def fetch_openfoodfacts_by_barcode(barcode: str) -> dict:
    data = fetch_json(PRODUCT_URL.format(barcode=parse.quote(barcode.strip())))
    product = data.get("product")
    if data.get("status") != 1 or not product:
        raise ExternalAPIError("Product not found for the provided barcode.")
    return {
        "barcode": product.get("code", ""),
        "product_name": product.get("product_name", ""),
        "brands": product.get("brands", ""),
        "ingredients_text": product.get("ingredients_text", ""),
        "category": product.get("categories", ""),
        "source": "openfoodfacts",
    }


def fetch_openfoodfacts_by_name(name: str) -> dict:
    data = fetch_json(SEARCH_URL.format(query=parse.quote(name.strip())))
    products = data.get("products", [])
    if not products:
        raise ExternalAPIError("Product not found for the provided name.")
    product = products[0]
    return {
        "barcode": product.get("code", ""),
        "product_name": product.get("product_name", ""),
        "brands": product.get("brands", ""),
        "ingredients_text": product.get("ingredients_text", ""),
        "category": product.get("categories", ""),
        "source": "openfoodfacts",
    }


def create_app():
    app = Flask(__name__)

    @app.get("/inventory")
    def get_inventory():
        return jsonify({"count": len(inventory_data), "items": inventory_data})

    @app.get("/inventory/<int:item_id>")
    def get_inventory_item(item_id):
        item = next((item for item in inventory_data if item["id"] == item_id), None)
        if not item:
            return jsonify({"error": "Inventory item not found."}), 404
        return jsonify(item)

    @app.post("/inventory")
    def create_inventory_item():
        data = flask_request.get_json(silent=True) or {}
        if not all(field in data for field in ["product_name", "price", "stock"]):
            return jsonify({"error": "product_name, price, and stock are required."}), 400

        item = {
            "id": max((item["id"] for item in inventory_data), default=0) + 1,
            "barcode": data.get("barcode", ""),
            "product_name": data["product_name"],
            "brands": data.get("brands", ""),
            "ingredients_text": data.get("ingredients_text", ""),
            "category": data.get("category", ""),
            "price": float(data["price"]),
            "stock": int(data["stock"]),
            "source": "manual",
        }

        if data.get("sync_from_api", True):
            try:
                if data.get("barcode"):
                    item.update(fetch_openfoodfacts_by_barcode(data["barcode"]))
                elif data.get("lookup_name"):
                    item.update(fetch_openfoodfacts_by_name(data["lookup_name"]))
            except ExternalAPIError as exc:
                return jsonify({"error": str(exc)}), 502

        inventory_data.append(item)
        return jsonify(item), 201

    @app.patch("/inventory/<int:item_id>")
    def update_inventory_item(item_id):
        item = next((item for item in inventory_data if item["id"] == item_id), None)
        if not item:
            return jsonify({"error": "Inventory item not found."}), 404

        data = flask_request.get_json(silent=True) or {}
        for field in ["barcode", "product_name", "brands", "ingredients_text", "category"]:
            if field in data:
                item[field] = data[field]
        if "price" in data:
            item["price"] = float(data["price"])
        if "stock" in data:
            item["stock"] = int(data["stock"])

        if data.get("sync_from_api"):
            try:
                if data.get("barcode"):
                    item.update(fetch_openfoodfacts_by_barcode(data["barcode"]))
                elif data.get("lookup_name"):
                    item.update(fetch_openfoodfacts_by_name(data["lookup_name"]))
            except ExternalAPIError as exc:
                return jsonify({"error": str(exc)}), 502

        return jsonify(item)

    @app.delete("/inventory/<int:item_id>")
    def delete_inventory_item(item_id):
        item = next((item for item in inventory_data if item["id"] == item_id), None)
        if not item:
            return jsonify({"error": "Inventory item not found."}), 404
        inventory_data.remove(item)
        return jsonify({"message": f"Inventory item {item_id} deleted."})

    @app.get("/inventory/external-search")
    def external_search():
        barcode = flask_request.args.get("barcode", "").strip()
        name = flask_request.args.get("name", "").strip()
        if not barcode and not name:
            return jsonify({"error": "Provide either a barcode or a name query."}), 400
        try:
            product = fetch_openfoodfacts_by_barcode(barcode) if barcode else fetch_openfoodfacts_by_name(name)
        except ExternalAPIError as exc:
            return jsonify({"error": str(exc)}), 502
        return jsonify(product)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
