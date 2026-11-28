#!/usr/bin/env python3
"""Idempotent Windows installer and startup menu for Astro Dwarf Session."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import re
import shutil
import tempfile
import urllib.request
import zipfile

LAUNCHER_DIR = Path(__file__).resolve().parent
ROOT = LAUNCHER_DIR.parent  # The Astro Dwarf Session application root
VENV = ROOT / 'myenv'
PYTHON = VENV / 'Scripts' / 'python.exe'
STAMP = VENV / '.astro_dwarf_launcher_install.json'
REQUIREMENTS = (ROOT / 'requirements.txt', ROOT / 'requirements-local.txt')
FFMPEG_DIR = LAUNCHER_DIR / 'tools' / 'ffmpeg'
FFMPEG_EXE = FFMPEG_DIR / 'ffmpeg.exe'
FFMPEG_ZIP_URL = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'
FFMPEG_HASH_URL = FFMPEG_ZIP_URL + '.sha256'


def use_local_ffmpeg() -> None:
    if FFMPEG_EXE.is_file():
        os.environ['PATH'] = str(FFMPEG_DIR) + os.pathsep + os.environ.get('PATH', '')


def ffmpeg_status() -> str:
    use_local_ffmpeg()
    exe = shutil.which('ffmpeg')
    if not exe:
        return 'Not installed / not in PATH'
    test = subprocess.run([exe, '-version'], capture_output=True, text=True, errors='replace')
    if test.returncode != 0:
        return f'Present but failed verification: {exe}'
    return f'Available: {exe}'


def install_ffmpeg() -> None:
    """Install verified Essentials ZIP into launcher/tools/ffmpeg, never Windows PATH."""
    if FFMPEG_EXE.is_file():
        print(f'Local FFmpeg already present: {FFMPEG_EXE}')
        return
    FFMPEG_DIR.parent.mkdir(parents=True, exist_ok=True)
    print('Downloading FFmpeg Essentials from gyan.dev (approx. 109 MB)...', flush=True)
    with tempfile.TemporaryDirectory(prefix='astro-ffmpeg-') as temp:
        tmp = Path(temp)
        archive = tmp / 'ffmpeg.zip'
        request = urllib.request.Request(FFMPEG_ZIP_URL, headers={'User-Agent':'AstroDwarfSessionLauncher/1.1'})
        with urllib.request.urlopen(request, timeout=120) as stream, archive.open('wb') as target:
            shutil.copyfileobj(stream, target)
        print('Downloading publisher SHA-256 checksum...', flush=True)
        hash_request = urllib.request.Request(FFMPEG_HASH_URL, headers={'User-Agent':'AstroDwarfSessionLauncher/1.1'})
        with urllib.request.urlopen(hash_request, timeout=40) as response:
            hash_text = response.read().decode('utf-8-sig')
        match = re.search(r'\b[a-fA-F0-9]{64}\b', hash_text)
        if not match:
            raise RuntimeError('Publisher checksum could not be parsed; installation cancelled.')
        expected = match.group(0).lower()
        h = hashlib.sha256()
        with archive.open('rb') as f:
            for block in iter(lambda: f.read(1024 * 1024), b''):
                h.update(block)
        if h.hexdigest() != expected:
            raise RuntimeError('FFmpeg ZIP SHA-256 mismatch. Installation cancelled.')
        print('SHA-256 verified. Extracting binaries...', flush=True)
        with zipfile.ZipFile(archive) as z:
            choices = {}
            for info in z.infolist():
                name = info.filename.replace('\\', '/')
                if info.is_dir():
                    continue
                for binary in ('ffmpeg.exe', 'ffprobe.exe', 'ffplay.exe'):
                    if name.lower().endswith('/bin/' + binary):
                        choices[binary] = info
            if 'ffmpeg.exe' not in choices or 'ffprobe.exe' not in choices:
                raise RuntimeError('The archive does not contain the expected FFmpeg binaries.')
            stage = tmp / 'ffmpeg'
            stage.mkdir()
            for binary, info in choices.items():
                with z.open(info) as source, (stage / binary).open('wb') as dest:
                    shutil.copyfileobj(source, dest)
        check = subprocess.run([str(stage / 'ffmpeg.exe'), '-version'], capture_output=True, text=True, errors='replace')
        if check.returncode:
            raise RuntimeError('Extracted ffmpeg.exe failed the execution test.')
        if FFMPEG_DIR.exists():
            raise RuntimeError(f'Target directory already exists: {FFMPEG_DIR}. Not overwriting any files.')
        stage.rename(FFMPEG_DIR)
    use_local_ffmpeg()
    print('FFmpeg installation complete: ' + str(FFMPEG_EXE), flush=True)



def run(*cmd: str, check: bool = True) -> int:
    print('> ' + ' '.join(map(str, cmd)), flush=True)
    result = subprocess.run([str(x) for x in cmd], cwd=ROOT, check=False)
    if check and result.returncode:
        raise RuntimeError(f'Command failed (exit {result.returncode}).')
    return result.returncode


def fingerprint() -> dict:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in REQUIREMENTS
    }


def stamp_valid(fp: dict) -> bool:
    if not STAMP.exists():
        return False
    try:
        info = json.loads(STAMP.read_text(encoding='utf-8'))
        if info.get('requirements') != fp or info.get('version') != 1:
            return False
        # Local --target install must physically exist; venv must have pip.
        if not (ROOT / 'dwarf_python_api' / '__init__.py').is_file():
            return False
        return run(str(PYTHON), '-m', 'pip', '--version', check=False) == 0
    except (OSError, ValueError, KeyError):
        return False


def install(force: bool = False) -> None:
    for p in REQUIREMENTS:
        if not p.is_file():
            raise RuntimeError(f'Missing requirements file: {p.name}')
    if not PYTHON.is_file():
        print('\nCreating myenv (one-time)...', flush=True)
        run(sys.executable, '-m', 'venv', str(VENV))
    fp = fingerprint()
    if not force and stamp_valid(fp):
        print('\nDependencies already installed and unchanged. Skipping pip.', flush=True)
        return
    print('\nInstalling/updating dependencies...', flush=True)
    # Invalidate marker BEFORE installing to avoid accepting a partial installation.
    STAMP.unlink(missing_ok=True)
    run(str(PYTHON), '-m', 'pip', 'install', '-r', 'requirements.txt')
    # Keep --target . exactly as specified upstream; it is not a venv install.
    run(str(PYTHON), '-m', 'pip', 'install', '-r', 'requirements-local.txt', '--target', '.')
    STAMP.write_text(json.dumps({'version': 1, 'requirements': fp}, indent=2), encoding='utf-8')
    print('Installation complete.', flush=True)


def repair_encoding() -> None:
    path = ROOT / 'dwarf_python_api' / 'lib' / 'websockets_testV2.py'
    if not path.exists():
        raise RuntimeError(f'API file missing: {path}')
    # Only invoke fix if invalid UTF-8; no second backup and no needless rewriting.
    try:
        path.read_bytes().decode('utf-8')
    except UnicodeDecodeError:
        helper = LAUNCHER_DIR / 'fix_source_encoding.py'
        if not helper.is_file():
            raise RuntimeError('Missing fix_source_encoding.py')
        print('\nRepairing Windows source encoding...', flush=True)
        run(str(PYTHON), str(helper), str(path))
    run(str(PYTHON), '-m', 'py_compile', str(path))


def main() -> int:
    os.chdir(ROOT)
    print('==============================================')
    print(' Astro Dwarf Session - installer and launcher')
    print('==============================================')
    if sys.version_info < (3, 10):
        print('Warning: this Python version may be too old for the project.')
    if not (ROOT / 'astro_dwarf_ui.py').is_file():
        raise RuntimeError(f'astro_dwarf_ui.py not found in parent directory: {ROOT}. Place this launcher folder directly under the project root.')
    print(f'Project directory: {ROOT}')
    install()
    repair_encoding()
    use_local_ffmpeg()
    while True:
        print('\n1. Start native application (Python GUI)')
        print('2. Start in browser (--no_native)')
        print('3. Reinstall/update dependencies')
        print('4. Install FFmpeg locally (RTSP live preview)')
        print('5. Check FFmpeg availability')
        print('0. Exit')
        try:
            choice = input('Choose [1/2/3/4/5/0]: ').strip()
        except (KeyboardInterrupt, EOFError):
            print()
            return 0
        if choice == '5':
            print(ffmpeg_status())
            continue
        if choice == '4':
            try:
                install_ffmpeg()
            except Exception as exc:
                print(f'FFmpeg installation failed: {exc}', file=sys.stderr)
                print('You can still start Astro Dwarf Session normally.')
            continue
        if choice == '0':
            return 0
        if choice == '3':
            install(force=True)
            repair_encoding()
            continue
        if choice in {'1', '2'}:
            use_local_ffmpeg()
            command = [str(PYTHON), 'astro_dwarf_ui.py']
            if choice == '2':
                command.append('--no_native')
            print('\nStarting. Press Ctrl+C to stop the server and return to the menu.\n', flush=True)
            try:
                code = run(*command, check=False)
            except KeyboardInterrupt:
                print('\nInterrupted.', flush=True)
                code = 130
            print(f'\nApplication stopped (exit code {code}).', flush=True)
            continue
        print('Invalid choice.')


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f'\nERROR: {exc}', file=sys.stderr, flush=True)
        sys.exit(1)
