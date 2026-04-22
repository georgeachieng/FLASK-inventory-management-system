import cli


def test_cli_list_command_outputs_inventory(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "request_json",
        lambda method, path, **kwargs: (200, {"count": 1, "items": [{"id": 1, "product_name": "Coffee"}]}),
    )

    exit_code = cli.main(["list"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert '"Coffee"' in captured.out


def test_cli_add_command_posts_payload(monkeypatch):
    captured = {}

    def fake_request_json(method, path, **kwargs):
        captured["method"] = method
        captured["path"] = path
        captured["payload"] = kwargs["payload"]
        return 201, {"id": 3, "product_name": "Tea"}

    monkeypatch.setattr(cli, "request_json", fake_request_json)

    exit_code = cli.main(["add", "--product-name", "Tea", "--price", "2.99", "--stock", "6", "--no-sync"])

    assert exit_code == 0
    assert captured["method"] == "POST"
    assert captured["path"] == "/inventory"
    assert captured["payload"]["sync_from_api"] is False


def test_cli_handles_connection_error(monkeypatch, capsys):
    monkeypatch.setattr(
        cli,
        "request_json",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("offline")),
    )

    exit_code = cli.main(["list"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert '"offline"' in captured.err
