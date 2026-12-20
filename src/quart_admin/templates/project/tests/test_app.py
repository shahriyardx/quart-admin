async def test_index(client):
    response = await client.get("/")
    assert response.status_code == 200
