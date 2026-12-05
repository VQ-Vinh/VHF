"""Xuất catalog HTML trong thư mục này ra PDF bằng Microsoft Edge (headless).

    python docs/brochure/build_catalog.py               # mọi *.html
    python docs/brochure/build_catalog.py vhf-rx-catalog.html
"""

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
EDGE_CANDIDATES = [
    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
    Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe",
]


def main() -> None:
    edge = next((p for p in EDGE_CANDIDATES if p.exists()), None)
    if edge is None:
        sys.exit("Không tìm thấy msedge.exe")
    names = sys.argv[1:] or [p.name for p in HERE.glob("*.html")]
    for name in names:
        src = (HERE / name).resolve()
        out = src.with_suffix(".pdf")
        subprocess.run(
            [str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={out}", src.as_uri()],
            check=True, capture_output=True,
        )
        print(out)


if __name__ == "__main__":
    main()
