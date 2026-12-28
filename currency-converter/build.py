"""Build the workflow from its four runtime assets with reproducible ZIP metadata."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
with ZipFile(root / 'Currency Converter.alfredworkflow', 'w') as archive:
    for name in ('convert.rb', 'icon.png', 'info.plist', 'lookup.sh'):
        entry = ZipInfo(name)
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, (root / 'src' / name).read_bytes(), ZIP_DEFLATED)
