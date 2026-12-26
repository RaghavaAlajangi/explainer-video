"""Wrap a scene module from stdin in the standard reel page: page.py <id> <title>."""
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
folder = pathlib.Path(__file__).parent / rid
folder.mkdir(exist_ok=True)
body = sys.stdin.buffer.read().decode("utf-8")
(folder / "index.html").write_bytes(PAGE.format(title=title, body=body).encode("utf-8"))
