# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files

flet_datas = collect_data_files(
    "flet",
    includes=[
        "controls/material/icons.json",
        "controls/cupertino/cupertino_icons.json",
    ],
)
flet_desktop_datas = collect_data_files("flet_desktop")

a = Analysis(
    ['src\\presentation\\flet\\__main__.py'],
    pathex=['.'],
    binaries=[],
    datas=flet_datas + flet_desktop_datas,
    hiddenimports=['win32com.client', 'pythoncom', 'pandas', 'openpyxl', 'reportlab', 'keyring', 'PIL', 'apscheduler'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SAP_Automation',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
