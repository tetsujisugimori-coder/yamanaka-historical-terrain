"""Optional A4 plot PDF from the editable SVGs. Requires Inkscape + pypdf."""
import json, pathlib, tempfile, subprocess, os, sys
from pypdf import PdfReader, PdfWriter
root = pathlib.Path(__file__).resolve().parent / "sheets"
data = json.loads((root / "drawings.json").read_text())
dst = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else pathlib.Path.cwd() / "R8-Architecture-drawings.pdf"
if dst.exists():
    raise FileExistsError(dst)
with tempfile.TemporaryDirectory(prefix="r8-a4-") as scratch:
    env=os.environ.copy()
    env.update(XDG_CACHE_HOME=scratch,XDG_CONFIG_HOME=scratch)
    writer=PdfWriter()
    for group in data["registry"]:
        for sheet in group["sheets"]:
            temp=pathlib.Path(scratch) / (sheet["id"] + ".pdf")
            subprocess.run(["inkscape",str(root / sheet["file"]),"--export-area-page",f"--export-filename={temp}"],env=env,check=True,stdout=subprocess.DEVNULL)
            page=PdfReader(temp).pages[0]
            assert abs(float(page.mediabox.width)*25.4/72-297) < .05
            assert abs(float(page.mediabox.height)*25.4/72-210) < .05
            writer.add_page(page)
    writer.add_metadata({"/Title":"山中城R8 建築研究図面（展示仮説）","/Subject":data["phase"]+" "+data["sha256"]})
    with dst.open("xb") as f:
        writer.write(f)
