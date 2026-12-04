"""Static packaging gate. This does not replace a real Server 2016 test."""
from pathlib import Path
import sys
import pefile

root = Path(sys.argv[1])
internal = root / '_internal'
required = ['python3.dll', 'python311.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'msvcp140.dll', 'msvcp140_1.dll', 'PySide6/QtCore.pyd', 'PySide6/Qt6Core.dll', 'PySide6/plugins/platforms/qwindows.dll']
for name in required:
    if not (internal / name).is_file():
        raise SystemExit('Missing packaged dependency: ' + name)
for path in internal.rglob('*'):
    if path.suffix.lower() not in ('.dll', '.pyd'):
        continue
    pe = pefile.PE(str(path), fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
    for entry in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []):
        if entry.dll.lower() == b'kernel32.dll':
            for symbol in entry.imports:
                if symbol.name in (b'SetThreadDescription', b'GetThreadDescription'):
                    raise SystemExit(f'Server 2016 incompatible static import: {path}: {symbol.name!r}')
    pe.close()
print('Required bundle files and known thread-description import checks passed.')
