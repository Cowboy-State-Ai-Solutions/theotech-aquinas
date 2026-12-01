"""Rebuild the bundled Bible JSON from the open-bibles USFX files.

    git clone --depth 1 https://github.com/seven1m/open-bibles /tmp/open-bibles
    python -I scripts/build_bible_json.py /tmp/open-bibles

Writes src/theotech/scripture/data/{dra,vulgate}.json.gz.
"""

import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from theotech.scripture.loaders import DATA_DIR, usfx_to_verses  # noqa: E402

SOURCES = {
    "dra.json.gz": ("eng-dra.usfx.xml", "Douay-Rheims (1899 American Edition)"),
    "vulgate.json.gz": ("lat-clementine.usfx.xml", "Clementine Vulgate"),
}


def main(src_dir: str) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    for out, (fname, title) in SOURCES.items():
        verses, prologues = usfx_to_verses((Path(src_dir) / fname).read_text(encoding="utf-8"))
        doc = {"translation": title, "versification": "vulgate", "license": "Public Domain",
               "source": f"https://github.com/seven1m/open-bibles/blob/master/{fname}", "verses": verses,
               "prologues": prologues}
        data = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        (DATA_DIR / out).write_bytes(gzip.compress(data, 9, mtime=0))
        print(f"{out}: {len(verses)} verses, {len(prologues)} prologues, {len(data) // 1024} KiB raw")


if __name__ == "__main__":
    main(sys.argv[1])
