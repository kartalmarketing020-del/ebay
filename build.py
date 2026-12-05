"""Build site/index.html from template.html and data/picks.json. Usage: python3 build.py"""
import json
import pathlib

root = pathlib.Path(__file__).parent
data = json.loads((root / "data/picks.json").read_text())
page = (root / "template.html").read_text().replace("/*DATA*/", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
(root / "site").mkdir(exist_ok=True)
(root / "site/index.html").write_text(page)
print("site/index.html", len(page), "bytes,", len(data["items"]), "items")
