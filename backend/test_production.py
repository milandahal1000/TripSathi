import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from frontend import FrontendFiles


@pytest.fixture
def client(tmp_path):
    (tmp_path / "index.html").write_text("<title>TripSathi</title>")
    (tmp_path / "credits.html").write_text("Photo credits")
    app = FastAPI()
    app.mount("/", FrontendFiles(tmp_path))
    return TestClient(app)


@pytest.mark.parametrize("page", ["/", "/about", "/contact", "/admin", "/status"])
def test_page_links_and_refreshes(client, page):
    for path in {page, page.rstrip("/") + "/"}:
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 200
        assert response.text == "<title>TripSathi</title>"
        assert client.head(path).status_code == 200


@pytest.mark.parametrize("path", ["/404", "/old/page?from=home", "/removed.html"])
def test_unknown_page_loads_recovery_screen_with_404(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert response.headers["x-robots-tag"] == "noindex"
    assert response.text == "<title>TripSathi</title>"
    assert client.head(path).status_code == 404


@pytest.mark.parametrize(
    "path", ["/api/missing", "/assets/missing", "/photos/lost", "/lost.js"]
)
def test_missing_resources_are_not_pages(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_static_documents_and_unsupported_methods(client):
    assert client.get("/credits.html").text == "Photo credits"
    assert client.post("/contact").status_code == 405
