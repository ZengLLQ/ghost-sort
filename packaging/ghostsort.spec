# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

block_cipher = None

added_files = [
    ('../config/default_rules.json', 'config'),
    ('../config/default_settings.json', 'config'),
    ('../assets', 'assets'),
    ('../Roboto_Mono', 'Roboto_Mono'),
]

a = Analysis(
    ['../src/ghostsort/__main__.py'],
    pathex=['../src'],
    binaries=[],
    datas=added_files,
    hiddenimports=[
        'pypdf',
        'docx',
        'openpyxl',
        'mutagen',
        'PIL',
        'PIL.Image',
        'sqlite3',
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='GhostSort',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
