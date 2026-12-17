"""Versioned standalone download names and their verified source paths."""
from io import BytesIO
import stat
import zipfile


def tool_asset_sources(version, macos=False, *, refactor_rids=('win-x64',)):
    # Keep the original order for manifests /5 and /6.
    assets = {
        f'SnippetTool-{version}-win-x64.exe': 'generation/snippets/win-x64/SnippetTool.exe',
        f'SnippetTool-{version}-linux-x64': 'generation/snippets/linux-x64/SnippetTool',
    }
    for rid in refactor_rids:
        suffix = '.exe' if rid == 'win-x64' else ''
        assets[f'RefactorTool-{version}-{rid}{suffix}'] = f'refactoring/{rid}/RefactorTool{suffix}'
        assets[f'RefactorTool-{version}-{rid}-notices.zip'] = f'refactoring/{rid}/notices.zip'
    if macos:
        assets[f'SnippetTool-{version}-osx-arm64'] = 'generation/snippets/osx-arm64/SnippetTool'
    return assets


def verify_notices_names(names):
    required = {'README.md', 'THIRD-PARTY-NOTICES.txt'}
    if not required <= names or not names - required or any(
            not name.startswith('licenses/') for name in names - required):
        raise ValueError('RefactorTool notices inventory mismatch')


def refactor_notices(files):
    verify_notices_names(set(files))
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()
