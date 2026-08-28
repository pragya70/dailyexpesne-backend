BASE = "2026-08-27T11:20:00+05:45"


def test_manual_transaction_autocategorized(auth_client):
    r = auth_client.post(
        "/api/v1/transactions",
        json={
            "amount": 850,
            "merchant": "Daraz Online",
            "transaction_date": BASE,
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["source"] == "MANUAL"
    assert body["category_id"] is not None  # matched "daraz" -> Shopping


def test_detected_transaction_and_duplicate(auth_client):
    payload = {
        "amount": 850,
        "currency": "NPR",
        "merchant": "XYZ Store",
        "provider": "ESEWA",
        "status": "SUCCESS",
        "source": "NOTIFICATION",
        "transaction_date": BASE,
        "external_reference": "abc123",
    }
    r1 = auth_client.post("/api/v1/transactions/detected", json=payload)
    assert r1.status_code == 200, r1.text
    assert r1.json()["duplicate"] is False
    first_id = r1.json()["transaction"]["id"]

    r2 = auth_client.post("/api/v1/transactions/detected", json=payload)
    assert r2.json()["duplicate"] is True
    assert r2.json()["transaction"]["id"] == first_id

    lst = auth_client.get("/api/v1/transactions").json()
    assert lst["total"] == 1


def test_stale_wrong_direction_capture_is_corrected_in_place(auth_client):
    # Buggy build stored a received transfer as an expense with the account
    # number as the "merchant".
    bad = {
        "amount": 270,
        "merchant": "A/C:###5511",
        "provider": "BANK",
        "status": "SUCCESS",
        "source": "NOTIFICATION",
        "transaction_type": "EXPENSE",
        "transaction_date": "2026-08-28T15:05:00+05:45",
    }
    r1 = auth_client.post("/api/v1/transactions/detected", json=bad)
    tid = r1.json()["transaction"]["id"]

    # Re-detected by the fixed build: same amount/provider, correct direction,
    # no account-number merchant, timestamp from the message body (~24m earlier).
    good = {
        **bad,
        "merchant": None,
        "transaction_type": "INCOME",
        "transaction_date": "2026-08-28T14:41:00+05:45",
    }
    r2 = auth_client.post("/api/v1/transactions/detected", json=good)
    assert r2.json()["duplicate"] is False
    assert r2.json()["transaction"]["id"] == tid  # same row, corrected
    assert r2.json()["transaction"]["transaction_type"] == "INCOME"

    lst = auth_client.get("/api/v1/transactions").json()
    assert lst["total"] == 1  # not a second row


def test_reviewed_capture_is_not_reconciled(auth_client):
    bad = {
        "amount": 270,
        "merchant": "A/C:###5511",
        "provider": "BANK",
        "source": "NOTIFICATION",
        "transaction_type": "EXPENSE",
        "transaction_date": "2026-08-28T15:05:00+05:45",
    }
    tid = auth_client.post(
        "/api/v1/transactions/detected", json=bad
    ).json()["transaction"]["id"]
    auth_client.put(f"/api/v1/transactions/{tid}", json={"is_reviewed": True})

    good = {**bad, "merchant": None, "transaction_type": "INCOME",
            "transaction_date": "2026-08-28T14:41:00+05:45"}
    r = auth_client.post("/api/v1/transactions/detected", json=good)
    # User already vetted the row - don't touch it; store the new one separately.
    assert auth_client.get("/api/v1/transactions").json()["total"] == 2
    assert r.json()["transaction"]["id"] != tid


def test_duplicate_without_reference_uses_time_window(auth_client):
    p = {
        "amount": 500,
        "merchant": "Tea Shop",
        "provider": "KHALTI",
        "transaction_date": BASE,
    }
    a = auth_client.post("/api/v1/transactions/detected", json=p)
    b = auth_client.post("/api/v1/transactions/detected", json=p)
    assert a.json()["duplicate"] is False
    assert b.json()["duplicate"] is True


def test_transaction_scoped_to_user(auth_client, client):
    tid = auth_client.post(
        "/api/v1/transactions",
        json={"amount": 100, "transaction_date": BASE},
    ).json()["id"]

    client.post(
        "/api/v1/auth/register",
        json={"email": "other@x.com", "password": "password123"},
    )
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "other@x.com", "password": "password123"},
    ).json()["access_token"]

    r = client.get(
        f"/api/v1/transactions/{tid}", headers={"Authorization": f"Bearer {tok}"}
    )
    assert r.status_code == 404


def test_update_and_delete(auth_client):
    tid = auth_client.post(
        "/api/v1/transactions",
        json={"amount": 100, "transaction_date": BASE},
    ).json()["id"]

    r = auth_client.put(f"/api/v1/transactions/{tid}", json={"amount": 250})
    assert r.status_code == 200
    assert float(r.json()["amount"]) == 250.0

    assert auth_client.delete(f"/api/v1/transactions/{tid}").status_code == 204
    assert auth_client.get(f"/api/v1/transactions/{tid}").status_code == 404
