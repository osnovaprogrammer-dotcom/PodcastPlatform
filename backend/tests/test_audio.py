import pytest

from backend import audio


@pytest.fixture
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(audio, "AUDIO", tmp_path)
    return tmp_path


def test_upload_and_replace(client, show, author, listener, account, storage):
    path = show + "/episodes/file"
    content = b"ID3" + bytes(40)
    payload = dict(data={"title": "Выпуск"}, files={"file": ("../test.MP3", content)})
    assert client.post(path, headers=listener, **payload).status_code == 403
    other = account("another", "author")
    assert client.post(path, headers=other, **payload).status_code == 403
    response = client.post(path, headers=author, **payload)
    assert response.status_code == 201
    item = response.json()
    assert item["audio_url"].startswith("/audio/uploads/")
    assert (storage / item["audio_url"][7:]).read_bytes() == content
    edit = f"/api/episodes/{item['id']}/file"
    assert client.put(edit, headers=other, **payload).status_code == 403
    payload["files"]["file"] = ("new.wav", b"RIFF1234WAVE" + bytes(40))
    changed = client.put(edit, headers=author, **payload).json()
    assert changed["audio_url"].endswith(".wav")
    assert client.get(show+"/episodes", headers=listener).json() == [changed]


def test_invalid_upload(client, show, author, storage, monkeypatch):
    path = show + "/episodes/file"
    payload = dict(data={"title":"Test"}, headers=author)
    for name in ("bad.mp3", "bad.html", "bad.wav"):
        assert client.post(path, files={"file":(name,b"bad")}, **payload).status_code == 422
    monkeypatch.setattr(audio, "LIMIT", 2)
    assert client.post(path, files={"file":("test.mp3",b"123")}, **payload).status_code == 413
    assert not list(storage.iterdir())
