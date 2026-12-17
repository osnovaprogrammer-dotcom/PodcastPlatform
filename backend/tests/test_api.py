import pytest


def test_auth(client, listener):
    assert client.get("/api/podcasts").status_code == 401
    assert client.get("/api/users/me", headers={"Authorization":"Bearer bad"}).status_code == 401
    data = dict(username="reader", password="wrong-password")
    assert client.post("/api/token", data=data).status_code == 401
    assert client.post("/api/users", json=dict(**data, role="listener")).status_code == 409
    assert client.post("/api/users", json=dict(**data, role="admin")).status_code == 422
    me = "/api/users/me"
    assert client.put(me, json=data, headers=listener).status_code == 200
    assert client.post("/api/token", data=data).status_code == 200
    assert client.delete(me, headers=listener).status_code == 204
    assert client.get(me, headers=listener).status_code == 401


def test_editor(client, show, author, listener, account):
    other = account("other", "author")
    assert client.delete(show, headers=other).status_code == 403
    data = dict(title="Новое", category="Кино", description="Описание")
    assert client.put(show, json=data, headers=author).json()["title"] == "Новое"
    assert client.post("/api/podcasts", json=data, headers=listener).status_code == 403
    path = show + "/episodes"
    track = dict(title="Выпуск", audio_url="javascript:bad")
    assert client.post(path, json=track, headers=author).status_code == 422
    track["audio_url"] = "https://example.org/song.mp3"
    assert client.post(path, json=track, headers=other).status_code == 403
    item = client.post(path, json=track, headers=author).json()
    url = f"/api/episodes/{item['id']}"
    assert client.get(path, headers=listener).json() == [item]
    assert client.get(url, headers=listener).json() == item
    assert client.delete(url, headers=other).status_code == 403
    track["title"] = "Новый"
    assert client.put(url, json=track, headers=author).json()["title"] == "Новый"
    assert client.delete(url, headers=author).status_code == 204
    assert client.get(url, headers=listener).status_code == 404
    assert client.delete(show, headers=author).status_code == 204
    assert client.get(show, headers=author).status_code == 404


@pytest.mark.parametrize("name,key,value,updated,stat,expected", [
    ("subscriptions", "notifications", True, False, "subscribers", 1),
    ("ratings", "score", 5, 3, "average", 3),
    ("donations", "amount", 20, 45, "income", 45),
])
def test_interactions(client, show, listener, author, account, name,key,value,updated,stat,expected):
    other = account("second", "listener")
    path = show + "/" + name
    body = {key:value}
    assert client.post(path, json=body, headers=author).status_code == 403
    result = client.post(path, json=body, headers=listener)
    assert result.status_code == 201
    if name != "donations":
        assert client.post(path, json=body, headers=listener).status_code == 409
    collection = "/api/" + name
    item = collection + "/" + str(result.json()["id"])
    assert client.get(collection, headers=listener).json() == [result.json()]
    assert client.get(item, headers=listener).json() == result.json()
    assert client.delete(item, headers=other).status_code == 403
    assert client.put(item, json={key:updated}, headers=listener).json()[key] == updated
    assert client.get(show, headers=author).json()[stat] == expected
    assert client.get(show, headers=listener).json()["income"] is None
    assert client.delete(item, headers=listener).status_code == 204
    assert not client.get(show, headers=author).json()[stat]


def test_statistics(client, show, author, listener, account):
    second = account("another", "listener")
    for user, score in [(listener, 4), (second, 5)]:
        client.post(show+"/ratings", json={"score":score}, headers=user)
        client.post(show+"/donations", json={"amount":50}, headers=user)
    info = client.get(show, headers=author).json()
    assert (info["average"], info["votes"], info["income"]) == (4.5, 2, 100)
    client.delete(show, headers=author)
    assert client.get("/api/ratings", headers=listener).json() == []


@pytest.mark.parametrize("kind,body", [("ratings", {"score":6}),("ratings", {"score":0}),
                                        ("donations", {"amount":-1}),("donations", {"amount":10001})])
def test_validation(client, show, listener, kind, body):
    assert client.post(show+"/"+kind, json=body, headers=listener).status_code == 422

