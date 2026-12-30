"""Open a Markdown file in a copy of the installed Windows build with the
editors built here, export it to PDF, and bring the PDF back.

    python3 tools/winvm_mdpdf.py FILE.md OUT_DIR

The copy is C:\\owcmp\\jaof\\test-app (made from the user's installed app
the first time); the editors of work/euro-office/sdkjs/deploy go into it.
The state of the document (changed or not, page size, sizes, fonts and
languages) goes to OUT_DIR/state.json. Uses officework's tools/winvm_pdf.py.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / "dev/officework/tools"))
import winvm_pdf as vm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIR = r"C:\owcmp\jaof"
APP = DIR + r"\test-app"
NODE = r"C:\Program Files\nodejs\node.exe"
TASK = "ja-office-mdpdf"
STATE = ('(function(){var w=window.editor?window:document.querySelector("iframe").contentWindow;var ed=w.editor;'
         'var d=ed.WordControl.m_oLogicDocument;return {modified:ed.asc_isDocumentModified(),'
         'page:[d.SectPr.PageSize.W,d.SectPr.PageSize.H],paras:d.GetAllParagraphs().map(function(p){'
         'var c=p.Content[0].Get_CompiledPr(false);return [c.FontSize,c.RFonts.EastAsia.Name,c.Lang.EastAsia]})}})()')
EXPORT = ('(function(){var w=window.editor?window:document.querySelector("iframe").contentWindow;'
          'w.editor.asc_DownloadAs(new w.Asc.asc_CDownloadOptions(w.Asc.c_oAscFileType.PDF));return "asked"})()')

RUNNER = r"""$doc = '%(doc)s'; $out = '%(dir)s\mdpdf'
Remove-Item "$out.done", "$out.state.json", "$out.export.json" -ErrorAction SilentlyContinue
# Another running Euro-Office would take the document (one app per user): stop
if (Get-Process | Where-Object { $_.Name -match '^(DesktopEditors|editors)$' }) {
    Set-Content "$out.state.json" 'another Euro-Office runs; nothing was done'
    Set-Content "$out.done" 'done'; exit
}
Get-ChildItem '%(dir)s\docs\*.pdf' -ErrorAction SilentlyContinue | Remove-Item
Start-Process -FilePath '%(app)s\DesktopEditors.exe' -ArgumentList '--remote-debugging-port=9222', ('"' + $doc + '"')
Start-Sleep -Seconds 50
& '%(node)s' '%(dir)s\cdpeval.mjs' 9222 '@%(dir)s\state.js' *> "$out.state.json"
& '%(node)s' '%(dir)s\cdpeval.mjs' 9222 '@%(dir)s\export.js' *> "$out.export.json"
Start-Sleep -Seconds 6
# The Save As window of the app has the focus, with the PDF's name filled
# in: press Enter only when the window in front is the test app's
Add-Type -AssemblyName System.Windows.Forms
Add-Type 'using System; using System.Runtime.InteropServices; public class W { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p); }'
$fpid = 0; [W]::GetWindowThreadProcessId([W]::GetForegroundWindow(), [ref]$fpid) | Out-Null
$front = Get-Process -Id $fpid -ErrorAction SilentlyContinue
if ($front -and $front.Path -like '%(app)s\*') { [System.Windows.Forms.SendKeys]::SendWait('{ENTER}') }
else { Add-Content "$out.export.json" ('not pressed: the front window is ' + $front.Path) }
Start-Sleep -Seconds 15
Get-Process | Where-Object { $_.Path -like '%(app)s\*' } | Stop-Process -Force
Start-Sleep -Seconds 3
Set-Content "$out.done" 'done'
"""


def main() -> int:
    md, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    user = vm.ps_ok("(Get-CimInstance Win32_ComputerSystem).UserName", 30).strip()
    prof = vm.ps_ok(f"(Get-CimInstance Win32_UserProfile | Where-Object {{ $_.LocalPath -like "
                    f"'*\\{user.split(chr(92))[-1]}' }}).LocalPath").strip()
    # Where the README says to unpack the release zip
    installed = prof + r"\AppData\Local\Programs\ja-office-9.3.10-windows-x64"
    vm.ps_ok(f"""New-Item -ItemType Directory -Force '{DIR}\\docs' | Out-Null
if (-not (Test-Path '{APP}')) {{ robocopy '{installed}' '{APP}' /E /NFL /NDL /NJH /NJS | Out-Null }}
Remove-Item '{APP}\\editors\\sdkjs\\word\\sdk-all.cache', '{APP}\\editors\\sdkjs\\word\\sdk-all.bin' -ErrorAction SilentlyContinue
# robocopy says 1 when it copied files
exit 0""",
             timeout=900)
    word = ROOT / "work/euro-office/sdkjs/deploy/sdkjs/word"
    for name in ("sdk-all-min.js", "sdk-all.js"):
        print("putting", name, file=sys.stderr)
        vm.put((word / name).read_bytes(), APP + "\\editors\\sdkjs\\word\\" + name)
    for name in ("cdpeval.mjs",):
        vm.put((Path(__file__).parent / name).read_bytes(), DIR + "\\" + name)
    vm.put(STATE.encode(), DIR + r"\state.js")
    vm.put(EXPORT.encode(), DIR + r"\export.js")
    remote = DIR + "\\docs\\" + md.name
    vm.put(md.read_bytes(), remote)
    text = RUNNER % {"doc": remote, "dir": DIR, "app": APP, "node": NODE}
    vm.put(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode("utf-8"), DIR + r"\mdpdf.ps1")
    vm.ps_ok(f"""
$a = New-ScheduledTaskAction -Execute powershell.exe -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File {DIR}\\mdpdf.ps1"
$p = New-ScheduledTaskPrincipal -UserId '{user}' -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName '{TASK}' -Action $a -Principal $p -Force | Out-Null
Remove-Item '{DIR}\\mdpdf.done' -ErrorAction SilentlyContinue
Start-ScheduledTask -TaskName '{TASK}'""")
    t0 = time.time()
    while vm.ps_ok(f"Test-Path '{DIR}\\mdpdf.done'").strip() != "True":
        if time.time() - t0 > 300:
            sys.exit("no result in 300s")
        time.sleep(5)
    vm.ps_ok(f"Unregister-ScheduledTask -TaskName '{TASK}' -Confirm:$false")
    for name in ("mdpdf.state.json", "mdpdf.export.json"):
        if vm.ps_ok(f"Test-Path '{DIR}\\{name}'").strip() == "True":
            (out_dir / name).write_bytes(vm.get(DIR + "\\" + name).decode("utf-16", "replace").encode())
    pdfs = vm.ps_ok(f"Get-ChildItem '{DIR}\\docs\\*.pdf' -ErrorAction SilentlyContinue | ForEach-Object {{ $_.FullName }}").split()
    for pdf in pdfs:
        (out_dir / Path(pdf.replace("\\", "/")).name).write_bytes(vm.get(pdf))
    print("pdfs:", pdfs or "none", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
