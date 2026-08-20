# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# تجميع الملفات المطلوبة (بدون قاعدة البيانات وملفات الترخيص)
datas = [
    ('logoo.png', '.'),
]

# إضافة مجلد pages بالكامل (كل ملفات .py)
if os.path.exists('pages'):
    for root, dirs, files in os.walk('pages'):
        for file in files:
            if file.endswith('.py'):
                src = os.path.join(root, file)
                dest = os.path.join('pages', os.path.relpath(root, 'pages'))
                datas.append((src, dest))

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'sqlite3',
        'tkinter',
        'tkinter.ttk',
        'PIL',
        'PIL.Image',
        'PIL.ImageTk',
        'pages',
        'pages.activation_page',
        'pages.login_page',
        'pages.dashboard_page',
        'pages.items_management_page',
        'pages.suppliers_page',
        'pages.customers_page',
        'pages.add_permission_page',
        'pages.withdraw_permission_page',
        'pages.inventory_page',
        'pages.item_movement_page',
        'pages.report_page',
        'pages.items_statement_page',
        'pages.supplier_account_page',
        'pages.customer_account_page',
        'pages.license_status_page',
        'pages.expenses_page',
        'pages.returns_page',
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

pyd = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyd,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='نظام_إدارة_المخزون',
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
    icon='logoo.png',
)