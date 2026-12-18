"""Rebuild the two Noto Serif SC subsets only when glyph coverage changes."""
from hashlib import sha256
from html import unescape
from pathlib import Path
import re
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

BASE = Path(__file__).resolve().parents[1]
SITE = BASE / "site"
ASSETS = SITE / "assets"
SOURCE = "https://raw.githubusercontent.com/google/fonts/8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf"
DIGEST = "050080d9255a86808f2945bffac582b31ef32bc36411ce29563b4961670c66f9"
WEIGHTS = {"heading.woff2": 700, "serif.woff2": 400}


def characters():
    paths = [*SITE.rglob("*.html"), *ASSETS.glob("*.js"), *ASSETS.glob("*.css")]
    text = unescape("".join(path.read_text(encoding="utf8") for path in paths))
    return set(map(ord, re.findall(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af]", text)))


def problems():
    required = characters()
    for name, weight in WEIGHTS.items():
        path = ASSETS / name
        if not path.exists():
            yield f"Missing font: {name}"
            continue
        with TTFont(path) as font:
            missing = required - font.getBestCmap().keys()
            if missing:
                yield f"{name}: {len(missing)} missing glyphs: " + "".join(map(chr, sorted(missing)[:32]))
            if font["name"].getDebugName(1) != "Noto Serif SC" or font["OS/2"].usWeightClass != weight:
                yield f"{name}: expected weight {weight}"


def ensure_fonts():
    if not list(problems()):
        return
    cache = BASE / ".shots" / "Noto.ttf"
    cache.parent.mkdir(exist_ok=True)
    if not cache.exists():
        with urlopen(SOURCE, timeout=90) as response:
            data = response.read()
        if sha256(data).hexdigest() != DIGEST:
            raise RuntimeError("Noto Serif SC download checksum mismatch")
        cache.write_bytes(data)
    if sha256(cache.read_bytes()).hexdigest() != DIGEST:
        raise RuntimeError(f"Unexpected font source in {cache}")
    required = characters()
    extras = set(range(32, 127)) | set(range(0x3000, 0x3040)) | set(range(0xff01, 0xff61)) | set(range(0x2010, 0x203c)) | {0xb7}
    with TTFont(cache) as font:
        missing = required - font.getBestCmap().keys()
        if missing:
            raise RuntimeError("Missing from source: " + "".join(map(chr, sorted(missing))))
        options = subset.Options()
        options.name_IDs = ["*"]
        job = subset.Subsetter(options)
        job.populate(unicodes=required | extras)
        job.subset(font)
        for name, weight in WEIGHTS.items():
            result = instantiateVariableFont(font, {"wght": weight}, updateFontNames=True)
            result.recalcTimestamp = False
            result.flavor = "woff2"
            result.save(ASSETS / name)
    errors = list(problems())
    if errors:
        raise RuntimeError(errors)


if __name__ == "__main__":
    ensure_fonts()
