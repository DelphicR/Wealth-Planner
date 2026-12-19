from wealth_planner import storage


def test_atomic_profile_update(tmp_path, monkeypatch):
    monkeypatch.setenv("WEALTH_DB",str(tmp_path/"test.db"))
    storage.save("Example",{"cash":1})
    storage.save("Example",{"cash":2})
    assert storage.names() == ["Example"]
    assert storage.load("Example") == {"cash":2}
