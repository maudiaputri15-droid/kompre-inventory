"""Frontend shell and static asset contract."""

import pytest


def test_index_page_serves_the_application_shell(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    html = response.get_data(as_text=True)
    assert '<html lang="id">' in html
    assert "Gudang Ledger" in html
    assert 'name="viewport"' in html
    for element_id in (
        "view-dashboard",
        "view-inventaris",
        "view-transaksi",
        "view-riwayat",
        "inventory-body",
        "recent-body",
        "history-body",
        "low-list",
        "search-input",
        "form-in",
        "form-out",
        "item-dialog",
        "detail-dialog",
        "confirm-dialog",
        "toast-region",
    ):
        assert f'id="{element_id}"' in html
    for view in ("dashboard", "inventaris", "transaksi", "riwayat"):
        assert f'data-view="{view}"' in html
    assert "/static/css/style.css" in html
    assert "/static/js/app.js" in html


@pytest.mark.parametrize(
    ("path", "mimetype"),
    [
        ("/static/css/style.css", "text/css"),
        ("/static/js/app.js", "text/javascript"),
    ],
)
def test_static_assets_are_served(client, path, mimetype):
    response = client.get(path)
    assert response.status_code == 200
    assert response.mimetype == mimetype
    assert response.get_data(as_text=True).strip()


def test_javascript_wires_the_api_endpoints(client):
    script = client.get("/static/js/app.js").get_data(as_text=True)
    for endpoint in (
        "/api/items",
        "/api/transactions/in",
        "/api/transactions/out",
        "/api/transactions",
        "/api/dashboard",
    ):
        assert endpoint in script
    assert "fetch(" in script