from fastapi.testclient import TestClient

from app import main


def setup_function():
    main.DB_PATH.unlink(missing_ok=True)
    main.init_db()


client = TestClient(main.app)


def test_service_probe_routes():
    assert client.get("/").json()["status"] == "ok"
    assert client.get("/json/version").status_code == 200


def account():
    response = client.post("/accounts")
    assert response.status_code == 201
    return response.json()["id"]


def test_transfer_moves_money():
    source, destination = account(), account()
    assert client.post(f"/accounts/{source}/deposit", json={"amount_paise": 1000}).status_code == 200
    response = client.post("/transfers", json={"from_account_id": source, "to_account_id": destination, "amount_paise": 350})
    assert response.status_code == 200
    assert client.get(f"/accounts/{source}/balance").json()["balance_paise"] == 650
    assert client.get(f"/accounts/{destination}/balance").json()["balance_paise"] == 350


def test_transfer_refused_without_enough_balance():
    source, destination = account(), account()
    response = client.post("/transfers", json={"from_account_id": source, "to_account_id": destination, "amount_paise": 1})
    assert response.status_code == 409
    assert client.get(f"/accounts/{source}/balance").json()["balance_paise"] == 0
    assert client.get(f"/accounts/{destination}/balance").json()["balance_paise"] == 0
