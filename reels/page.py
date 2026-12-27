"""Wrap a scene module from stdin in the standard reel page: page.py <id> <title>.

A new reel's folder gets the first free posting date in front. An existing reel keeps its folder.
"""
import datetime
import pathlib
import sys

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
</head>
<body>
<script type="module">
{body}</script>
</body>
</html>
"""

rid, title = sys.argv[1:3]
out = pathlib.Path(__file__).parent.parent / "out"
folder = next((p for p in [out / rid, *out.glob(f"????-??-??-{rid}")] if p.is_dir()), None)
if folder is None:
    day = datetime.date.today() + datetime.timedelta(days=1)
    while any(out.glob(f"{day}-*")):
        day += datetime.timedelta(days=1)
    folder = out / f"{day}-{rid}"
    folder.mkdir(parents=True)
body = sys.stdin.buffer.read().decode("utf-8")
(folder / "index.html").write_bytes(PAGE.format(title=title, body=body).encode("utf-8"))
print(folder.name)
