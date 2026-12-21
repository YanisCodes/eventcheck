def test_health_is_light_and_public(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200
