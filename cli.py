import argparse
import json
import os
import sys
from urllib import error, request


DEFAULT_API_URL = os.environ.get("INVENTORY_API_URL", "http://127.0.0.1:5000")


def request_json(method, path, payload=None, base_url=DEFAULT_API_URL):
    url = f"{base_url.rstrip('/')}{path}"
    data = None
    headers = {"Accept": "application/json"}

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = request.Request(url, data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=10) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        return exc.code, json.loads(body) if body else {"error": str(exc)}
    except error.URLError as exc:
        raise RuntimeError("Could not connect to the inventory API.") from exc


def build_parser():
    parser = argparse.ArgumentParser(description="CLI for the inventory management API.")
    parser.add_argument("--base-url", default=DEFAULT_API_URL)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list")

    get_parser = subparsers.add_parser("get")
    get_parser.add_argument("id", type=int)

    add_parser = subparsers.add_parser("add")
    add_parser.add_argument("--product-name", required=True)
    add_parser.add_argument("--price", required=True, type=float)
    add_parser.add_argument("--stock", required=True, type=int)
    add_parser.add_argument("--barcode")
    add_parser.add_argument("--brands")
    add_parser.add_argument("--ingredients-text")
    add_parser.add_argument("--category")
    add_parser.add_argument("--lookup-name")
    add_parser.add_argument("--no-sync", action="store_true")

    update_parser = subparsers.add_parser("update")
    update_parser.add_argument("id", type=int)
    update_parser.add_argument("--product-name")
    update_parser.add_argument("--price", type=float)
    update_parser.add_argument("--stock", type=int)
    update_parser.add_argument("--barcode")
    update_parser.add_argument("--brands")
    update_parser.add_argument("--ingredients-text")
    update_parser.add_argument("--category")
    update_parser.add_argument("--lookup-name")
    update_parser.add_argument("--sync-from-api", action="store_true")

    delete_parser = subparsers.add_parser("delete")
    delete_parser.add_argument("id", type=int)

    find_parser = subparsers.add_parser("find-api")
    find_group = find_parser.add_mutually_exclusive_group(required=True)
    find_group.add_argument("--barcode")
    find_group.add_argument("--name")

    return parser


def print_response(status, payload):
    if 200 <= status < 300:
        print(json.dumps(payload, indent=2))
        return 0
    print(json.dumps(payload, indent=2), file=sys.stderr)
    return 1


def main(argv=None):
    args = build_parser().parse_args(argv)

    try:
        if args.command == "list":
            return print_response(*request_json("GET", "/inventory", base_url=args.base_url))

        if args.command == "get":
            return print_response(*request_json("GET", f"/inventory/{args.id}", base_url=args.base_url))

        if args.command == "add":
            payload = {
                "product_name": args.product_name,
                "price": args.price,
                "stock": args.stock,
                "barcode": args.barcode,
                "brands": args.brands,
                "ingredients_text": args.ingredients_text,
                "category": args.category,
                "lookup_name": args.lookup_name,
                "sync_from_api": not args.no_sync,
            }
            return print_response(
                *request_json("POST", "/inventory", payload=payload, base_url=args.base_url)
            )

        if args.command == "update":
            payload = {
                key: value
                for key, value in {
                    "product_name": args.product_name,
                    "price": args.price,
                    "stock": args.stock,
                    "barcode": args.barcode,
                    "brands": args.brands,
                    "ingredients_text": args.ingredients_text,
                    "category": args.category,
                    "lookup_name": args.lookup_name,
                    "sync_from_api": args.sync_from_api,
                }.items()
                if value is not None
            }
            return print_response(
                *request_json("PATCH", f"/inventory/{args.id}", payload=payload, base_url=args.base_url)
            )

        if args.command == "delete":
            return print_response(*request_json("DELETE", f"/inventory/{args.id}", base_url=args.base_url))

        query = f"?barcode={args.barcode}" if args.barcode else f"?name={args.name}"
        return print_response(
            *request_json("GET", f"/inventory/external-search{query}", base_url=args.base_url)
        )
    except RuntimeError as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
