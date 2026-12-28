"""Build the workflow from the runtime assets with reproducible ZIP metadata."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
with ZipFile(root / 'Quick Currency.alfredworkflow', 'w') as archive:
    files = ['convert.rb', 'icon.png', 'info.plist', 'lookup.sh', 'flags/LICENSE']
    files.extend('flags/' + flag.name for flag in sorted((root / 'src/flags').glob('[A-Z][A-Z][A-Z].png')))
    for name in files:
        entry = ZipInfo(name)
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, (root / 'src' / name).read_bytes(), ZIP_DEFLATED)
