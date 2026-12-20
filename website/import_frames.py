"""Import original installer frames from a successful TuxOS Sid VM run."""
from pathlib import Path
import re
import shutil
import sys
from PIL import Image

def update(root, frames, number, run):
    assert number.isdecimal() and run.isdecimal()
    folder = f"docs/screenshots/installer-{number}"
    required = {f"installer-{lang}" for lang in ("de","en","fr","it","es","nl","pt-BR","ja")}
    required.update(("keyboard","region","drive","account","review","installation","complete"))
    for name in required:
        frame = frames / (name + ".png")
        if frame.is_symlink() or not frame.is_file():
            raise ValueError(name)
        with Image.open(frame) as image:
            assert image.format == "PNG" and image.width >= 640 and image.height >= 450, name
            image.verify()
    updated = {}
    used = set()
    for path in root.glob("README*.md"):
        data = path.read_text()
        old, = set(re.findall(r"docs/screenshots/installer-(\d+)/", data))
        if int(old) > int(number):
            raise ValueError("Newer screenshots already present")
        lines = data.splitlines(keepends=True)
        links = 0
        images = 0
        for i, line in enumerate(lines):
            if f"docs/screenshots/installer-{old}/" in line:
                used.add(re.search(r"installer-\d+/([\w-]+)\.png", line)[1])
                images += 1
            elif f" {old}](" in line and "/actions/runs/" in line:
                line = re.sub(r"(/actions/runs/)\d+", lambda m: m[1]+run, line)
                links += 1
            else:
                continue
            lines[i] = re.sub(rf"(?<!\d){old}(?!\d)", number, line)
        assert images == 8 and links == 1, path
        updated[path] = "".join(lines)
    assert len(updated) == 8 and used == required
    destination = root / folder
    destination.mkdir(parents=True, exist_ok=True)
    for name in required:
        shutil.copyfile(frames / (name + ".png"), destination / (name + ".png"))
    for path, data in updated.items():
        path.write_text(data)

if __name__ == "__main__":
    update(Path.cwd(), Path(sys.argv[1]), sys.argv[2], sys.argv[3])
