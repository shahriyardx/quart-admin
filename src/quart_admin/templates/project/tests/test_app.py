async def test_index(client):
    response = await client.get("/")
    assert response.status_code == 200


async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert (await response.get_json())["status"] == "ok"


async def test_unknown_page_shows_404_page(client):
    response = await client.get("/no-such-page")
    assert response.status_code == 404
    assert "Not Found" in await response.get_data(as_text=True)


async def test_forms_need_csrf_token(app, client):
    @app.post("/form")
    async def form() -> str:
        return "ok"

    assert (await client.post("/form", form={})).status_code == 400

    async with client.session_transaction() as session:
        session["csrf_token"] = "token"
    assert (await client.post("/form", form={"csrf_token": "wrong"})).status_code == 400
    assert (await client.post("/form", form={"csrf_token": "token"})).status_code == 200
    assert (await client.post("/form", json={})).status_code == 200  # JSON skips the check
