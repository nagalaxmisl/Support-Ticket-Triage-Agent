from app import create_app


def get_test_client():
    app = create_app()
    app.testing = True
    return app.test_client()


def test_triage_happy_path():
    client = get_test_client()

    response = client.post(
        "/triage",
        json={"description": "Checkout keeps failing with error 500 on mobile."},
    )

    assert response.status_code == 200
    data = response.get_json()

    # Basic shape
    for key in [
        "summary",
        "category",
        "severity",
        "known_issue",
        "related_issues",
        "next_action",
    ]:
        assert key in data

    assert isinstance(data["related_issues"], list)


def test_triage_missing_description():
    client = get_test_client()

    response = client.post("/triage", json={})
    assert response.status_code == 400

    data = response.get_json()
    assert "error" in data


def test_triage_very_long_description():
    client = get_test_client()

    long_text = "error 500 on mobile " * 500  # very long description
    response = client.post("/triage", json={"description": long_text})

    assert response.status_code == 200
    data = response.get_json()

    assert isinstance(data["summary"], str)
    assert len(data["summary"]) > 0
