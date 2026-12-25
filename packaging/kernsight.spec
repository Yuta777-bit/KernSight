from pathlib import Path
import sys
root=Path(SPECPATH).parent
icon=str(root/"packaging/windows/k.ico") if sys.platform=="win32" else None
a=Analysis([str(root/"scripts/console.py"),str(root/"scripts/desktop.py")],pathex=[str(root)],datas=[(str(root/"kernsight/resources"),"kernsight/resources")],hiddenimports=["PySide6.QtSvg"],excludes=["tkinter","pytest","pytestqt"])
pyz=PYZ(a.pure)
shared=a.scripts[:-2]
cli=EXE(pyz,shared+[a.scripts[-2]],[],exclude_binaries=True,name="kernsight",console=True,icon=icon,upx=False)
desktop=EXE(pyz,shared+[a.scripts[-1]],[],exclude_binaries=True,name="KernSightDesktop",console=False,icon=icon,upx=False)
coll=COLLECT(cli,desktop,a.binaries,a.datas,name="KernSight",upx=False)
