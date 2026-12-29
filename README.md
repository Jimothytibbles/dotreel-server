# DotReel Server

Streams a folder of videos to devices on your home network. Needs Python 3.9+, no packages.

- Run: double-click `dotreel.pyw` (or `python dotreel.pyw`)
- Test: `python test_server.py`
- API: `GET /api/videos?key=KEY` lists videos; `GET <url>?key=KEY` streams one (seeking works)
- MP4 (H.264 + AAC) plays most reliably. MKV often fails in browsers.
- Traffic is unencrypted. Do not port-forward it to the internet.
- Windows exe: download `DotReel.exe` from Releases (push a `v*` tag to build one)
