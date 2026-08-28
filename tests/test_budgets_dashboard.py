BASE = "2026-08-27T11:20:00+05:45"


def _category_id(client, name):
    for c in client.get("/api/v1/categories").json():
        if c["name"] == name:
            return c["id"]
    raise AssertionError(name)


def test_budget_progress_and_dashboard(auth_client):
    food = _category_id(auth_client, "Food")

    auth_client.post(
        "/api/v1/budgets",
        json={"category_id": food, "amount": 10000, "year": 2026, "month": 8},
    )
    auth_client.post(
        "/api/v1/transactions",
        json={
            "amount": 2500,
            "category_id": food,
            "transaction_type": "EXPENSE",
            "transaction_date": BASE,
        },
    )

    b = auth_client.get("/api/v1/budgets").json()[0]
    assert b["spent"] == 2500.0
    assert b["remaining"] == 7500.0
    assert b["percent_used"] == 25.0

    d = auth_client.get("/api/v1/dashboard").json()
    assert d["total_expense"] == 2500.0
    assert d["budget"] == 10000.0
    assert d["remaining_budget"] == 7500.0
    assert d["top_categories"][0]["category"] == "Food"


def test_monthly_report(auth_client):
    auth_client.post(
        "/api/v1/transactions",
        json={"amount": 1000, "transaction_type": "EXPENSE", "transaction_date": BASE},
    )
    auth_client.post(
        "/api/v1/transactions",
        json={"amount": 5000, "transaction_type": "INCOME", "transaction_date": BASE},
    )
    r = auth_client.get("/api/v1/reports/monthly?month=2026-08").json()
    assert r["total_expense"] == 1000.0
    assert r["total_income"] == 5000.0
    assert r["net"] == 4000.0
