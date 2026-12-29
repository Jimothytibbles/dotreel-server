import tempfile, urllib.request as u
from pathlib import Path
import server

with tempfile.TemporaryDirectory() as d:
    Path(d, "a b.mp4").write_bytes(b"0123456789")
    s = server.start(d, "k", 0)
    base = f"http://127.0.0.1:{s.server_port}"
    assert b"a%20b.mp4" in u.urlopen(base + "/api/videos?key=k").read()
    req = u.Request(base + "/video/a%20b.mp4?key=k", headers={"Range": "bytes=2-4"})
    assert u.urlopen(req).read() == b"234"
    for bad in ("/api/videos", "/video/..%2Fsecret.mp4?key=k"):
        try:
            u.urlopen(base + bad)
            raise AssertionError(bad)
        except u.HTTPError as e:
            assert e.code in (401, 404)
    server.stop(s)
print("OK")
