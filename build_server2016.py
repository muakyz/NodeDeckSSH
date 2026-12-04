"""Build on Windows with Python 3.11; no runtime installer runs on the target."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def run(*args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)

def find_crt():
    override = os.environ.get('NODEDECK_CRT_DIR')
    if override:
        candidates = [Path(override)]
    else:
        vswhere = Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Microsoft Visual Studio/Installer/vswhere.exe'
        if not vswhere.is_file():
            raise RuntimeError('Build PC needs Visual Studio C++ redistributable files. Set NODEDECK_CRT_DIR to the licensed x64 Microsoft.VC143.CRT directory.')
        installs = json.loads(subprocess.check_output([str(vswhere), '-all', '-products', '*', '-format', 'json'], text=True))
        candidates = []
        for item in installs:
            candidates.extend(Path(item['installationPath']).glob('VC/Redist/MSVC/*/x64/Microsoft.VC*.CRT'))
        candidates.sort(key=lambda p: tuple(int(x) for x in p.parts[-3].split('.') if x.isdigit()), reverse=True)
    required = ['msvcp140.dll', 'msvcp140_1.dll', 'vcruntime140.dll', 'vcruntime140_1.dll']
    for candidate in candidates:
        if all((candidate / n).is_file() for n in required):
            return candidate
    raise RuntimeError('Complete x64 Visual C++ CRT directory not found; refusing to produce an incomplete installer.')

def main():
    if sys.platform != 'win32' or sys.version_info[:2] != (3, 11):
        raise RuntimeError('Run on the Windows build PC with 64-bit Python 3.11.')
    import struct
    if struct.calcsize('P') != 8:
        raise RuntimeError('64-bit Python is required.')
    crt = find_crt()
    envdir = ROOT / '.venv-server2016'
    if envdir.exists():
        shutil.rmtree(envdir)
    run(sys.executable, '-m', 'venv', envdir)
    python = envdir / 'Scripts/python.exe'
    run(python, '-m', 'pip', 'install', '--only-binary=:all:', '-r', 'requirements-server2016.txt')
    args = [python, '-m', 'PyInstaller', '--clean', '--noconfirm', '--onedir', '--windowed',
            '--name', 'NodeDeckSSH', '--distpath', 'dist-server2016', '--workpath', 'build-server2016',
            '--icon', 'assets/nodedeck.ico', '--add-data', 'assets;assets', '--collect-all', 'winpty',
            '--copy-metadata', 'pykeepass', '--hidden-import', 'win32timezone']
    for library in sorted(crt.glob('*.dll')):
        args += ['--add-binary', f'{library};.']
    args += ['--add-binary', f'{Path(sys.base_prefix) / "python3.dll"};.', 'launcher.py']
    run(*args)
    # Put CRT beside both the executable (bootloader) and Python/Qt in _internal.
    app = ROOT / 'dist-server2016/NodeDeckSSH'
    for library in crt.glob('*.dll'):
        shutil.copy2(library, app / library.name)
        shutil.copy2(library, app / '_internal' / library.name)
    run(python, 'verify_server2016_bundle.py', app)
    (app / 'BUILD-INFO.txt').write_text('NodeDeck SSH 0.10.5 Server 2016 candidate\nPython: ' + sys.version + '\nCRT source: ' + str(crt) + '\nServer 2016 acceptance test required.\n', encoding='utf-8')
    iscc = shutil.which('ISCC.exe')
    if not iscc:
        for var in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
            parent = Path(os.environ.get(var, '.'))
            for rel in ('Inno Setup 6/ISCC.exe', 'Programs/Inno Setup 6/ISCC.exe'):
                if (parent / rel).is_file():
                    iscc = str(parent / rel)
    if not iscc:
        raise RuntimeError('Install Inno Setup 6 on the BUILD PC, not on the target server.')
    run(iscc, 'NodeDeckInstaller-Server2016.iss')

if __name__ == '__main__':
    main()
