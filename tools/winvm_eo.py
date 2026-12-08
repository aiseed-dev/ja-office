"""Try a released Windows build of ja-office in officework's win11 VM.

    python3 tools/winvm_eo.py URL_OF_ZIP OUT_DIR DOC...

Downloads the zip into C:\\owcmp\\jaof, unpacks it, then for each document
starts DesktopEditors.exe as the signed-in user with a debugging port, takes
a screenshot of the editor (and, for .md, the fonts, sizes and languages of
its paragraphs) with node, and stops the app again. Uses officework's
tools/winvm_pdf.py (not changed). The VM must already run, signed in.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / "dev/officework/tools"))
import winvm_pdf as vm  # noqa: E402

HERE = Path(__file__).resolve().parent
DIR = r"C:\owcmp\jaof"
NODE = r"C:\Program Files\nodejs\node.exe"
TASK = "ja-office-try"
MD_EVAL = ('(function(){var w=window.editor?window:document.querySelector("iframe").contentWindow;'
           'var d=w.editor.WordControl.m_oLogicDocument;return d.GetAllParagraphs().map(function(p){'
           'var c=p.Content[0].Get_CompiledPr(false);return [p.GetText().slice(0,8),c.FontSize,'
           'c.RFonts.Ascii.Name,c.RFonts.EastAsia.Name,c.Lang.Val,c.Lang.EastAsia]})})()')

# Run as the signed-in user: one document per start, as closing a window with
# several documents asks a question
RUNNER = r"""param($exe, $doc, $out, $eval)
$done = "$out.done"
Remove-Item $done -ErrorAction SilentlyContinue
Start-Process -FilePath $exe -ArgumentList '--remote-debugging-port=9222', ('"' + $doc + '"')
Start-Sleep -Seconds 50
& '%(node)s' '%(dir)s\cdpshot.mjs' 9222 $out *> "$out.log"
if ($eval) { & '%(node)s' '%(dir)s\cdpeval.mjs' 9222 "@$eval" *> "$out.json" }
# DesktopEditors.exe hands the window to editors.exe: stop only ours
Get-Process | Where-Object { $_.Path -like '%(dir)s\*' } | Stop-Process -Force
Start-Sleep -Seconds 3
Set-Content $done 'done'
"""


def main() -> int:
    url, out_dir, docs = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    out_dir.mkdir(parents=True, exist_ok=True)
    user = vm.ps_ok("(Get-CimInstance Win32_ComputerSystem).UserName", 30).strip()
    if not user:
        sys.exit("nobody is signed in to Windows")
    name = url.rsplit("/", 1)[1]
    zip_path = DIR + "\\" + name
    app = DIR + "\\" + name[:-4]
    vm.ps_ok(f"New-Item -ItemType Directory -Force '{DIR}\\docs' | Out-Null")
    print("downloading", url, file=sys.stderr)
    vm.ps_ok(f"""if (-not (Test-Path '{zip_path}')) {{ $ProgressPreference='SilentlyContinue';
Invoke-WebRequest -UseBasicParsing -Uri '{url}' -OutFile '{zip_path}.part'; Move-Item '{zip_path}.part' '{zip_path}' }}
if (-not (Test-Path '{app}')) {{ tar.exe -xf '{zip_path}' -C '{DIR}' }}""", timeout=3600)
    exe = app + r"\DesktopEditors.exe"
    vm.ps_ok(f"if (-not (Test-Path '{exe}')) {{ throw 'no {exe}' }}")
    for script in ("cdpshot.mjs", "cdpeval.mjs"):
        vm.put((HERE / script).read_bytes(), DIR + "\\" + script)
    vm.put(MD_EVAL.encode(), DIR + r"\md-eval.js")
    text = RUNNER % {"node": NODE, "dir": DIR}
    vm.put(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"), DIR + r"\run.ps1")
    for doc in docs:
        doc = Path(doc)
        remote = DIR + "\\docs\\" + doc.name
        vm.put(doc.read_bytes(), remote)
        shot = DIR + "\\" + doc.stem + ".png"
        evalarg = f" -eval '{DIR}\\md-eval.js'" if doc.suffix == ".md" else ""
        # -File passes quotes on as part of the values: the values go into a
        # script of their own instead
        call = f"& '{DIR}\\run.ps1' -exe '{exe}' -doc '{remote}' -out '{shot}'{evalarg}\r\n"
        vm.put(b"\xef\xbb\xbf" + call.encode("utf-8"), DIR + "\\run-doc.ps1")
        vm.ps_ok(f"""
$a = New-ScheduledTaskAction -Execute powershell.exe -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File {DIR}\\run-doc.ps1"
$p = New-ScheduledTaskPrincipal -UserId '{user}' -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName '{TASK}' -Action $a -Principal $p -Force | Out-Null
Remove-Item '{shot}.done' -ErrorAction SilentlyContinue
Start-ScheduledTask -TaskName '{TASK}'""")
        t0 = time.time()
        while vm.ps_ok(f"Test-Path '{shot}.done'").strip() != "True":
            if time.time() - t0 > 300:
                sys.exit(f"{doc.name}: no result in 300s")
            time.sleep(5)
        for ext, local in (("", doc.stem + ".png"), (".log", doc.stem + ".log"), (".json", doc.stem + ".json")):
            if vm.ps_ok(f"Test-Path '{shot}{ext}'").strip() == "True":
                (out_dir / local).write_bytes(vm.get(shot + ext))
        print("done", doc.name, file=sys.stderr)
    vm.ps_ok(f"Unregister-ScheduledTask -TaskName '{TASK}' -Confirm:$false")
    return 0


if __name__ == "__main__":
    sys.exit(main())
