async def test___app___index(client):
    response = await client.get("/__app__/")
    assert response.status_code == 200
