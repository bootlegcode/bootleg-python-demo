from datetime import datetime
from email.utils import parsedate_to_datetime

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_message_is_live_and_escaped(tmp_path, monkeypatch):
    config = tmp_path / "message.txt"
    monkeypatch.setenv("MESSAGE_FILE", str(config))
    config.write_text("First dispatch")
    assert "First dispatch" in client.get("/").text
    config.write_text("<script>updated</script>")
    assert "&lt;script&gt;updated&lt;/script&gt;" in client.get("/").text
    assert client.get("/static/site.css").status_code == 200


def test_clock():
    clock = client.get("/api/time").json()
    instant = datetime.fromisoformat(clock["iso8601"])
    assert clock["american_date"] == instant.strftime("%m/%d/%Y")
    assert clock["everyone_else_date"] == instant.strftime("%d/%m/%Y")
    for stamp in (
        instant,
        parsedate_to_datetime(clock["http_date"]),
    ):
        assert int(stamp.timestamp()) == clock["unix_seconds"]


def test_random():
    assert 1 <= client.get("/api/random").json()["number"] <= 100
