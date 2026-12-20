async def test_[[ app ]]_index(client):
    response = await client.get("/[[ app ]]/")
    assert response.status_code == 200
