"""Import original installer frames from a successful TuxOS Sid VM run."""
from pathlib import Path
import shutil
import sys
from PIL import Image

def update(root, frames, number, run):
    assert number.isdecimal() and run.isdecimal()
    folder = root / "docs/screenshots/installer-current"
    required = {f"installer-{lang}" for lang in ("de","en","fr","it","es","nl","pt-BR","ja")}
    required.update(("keyboard","region","drive","account","review","installation","complete"))
    desktop = {"greeter-1", "plasma-discover", "tuxupdate"}
    for name in required | desktop:
        frame = frames / (name + ".png")
        if frame.is_symlink() or not frame.is_file():
            raise ValueError(name)
        with Image.open(frame) as image:
            assert image.format == "PNG" and image.width >= 640 and image.height >= 450, name
            image.verify()
    for directory, names in ((folder, required), (root / "docs/screenshots/desktop-current", desktop)):
        directory.mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copyfile(frames / (name + ".png"), directory / (name + ".png"))

if __name__ == "__main__":
    update(Path.cwd(), Path(sys.argv[1]), sys.argv[2], sys.argv[3])
