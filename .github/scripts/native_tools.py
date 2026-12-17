"""Build and admit platform-native tool outputs for one immutable source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
from release_common import LEGACY_SNIPPET_RIDS, source_refactor_rids, source_snippet_rids
from release_tool_assets import verify_notices_names

RUNTIMES = {'win-x64': ('Windows', 'AMD64', ('snippets',)),
            'linux-x64': ('Linux', 'x86_64', ('snippets',)),
            'osx-arm64': ('Darwin', 'arm64', ('snippets',))}
PROJECTS = {'snippets': 'generation/snippet-tool/SnippetTool.csproj'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_macos_snippet(repository, output, work, version, rid, environment):
    publisher = repository / 'src/tools/dotnet/generation/Publish-Snippets.ps1'
    subprocess.run(['pwsh', '-NoProfile', '-File', str(publisher), '-Version', version,
                    '-RuntimeIdentifier', rid, '-NativeAot', '-OutputRoot', str(work)],
                   check=True, env=environment)
    published = work / f'SnippetTool-{version}-{rid}-aot' / 'publish'
    # The trial tar already includes this tar-specific metadata. The release
    # bundle describes these same publish bytes with generation.json instead.
    (published / 'package.json').unlink()
    destination = output / 'snippets' / rid
    destination.parent.mkdir()
    published.rename(destination)


def build(repository, output, work, version, commit, rid):
    system, machine, selected = RUNTIMES[rid]
    if platform.system() != system or platform.machine().lower() != machine.lower():
        raise ValueError('Native AOT requires the selected OS/architecture runner')
    if subprocess.check_output(['git', '-C', str(repository), 'rev-parse', 'HEAD'], text=True).strip() != commit:
        raise ValueError('Native source commit mismatch')
    if rid not in source_snippet_rids(repository, commit):
        raise ValueError('Native runtime not selected by source')
    if subprocess.check_output(['git', '-C', str(repository), 'status', '--porcelain', '--untracked-files=all']):
        raise ValueError('Clean native source checkout required')
    if output.exists() or work.exists():
        raise ValueError('Choose fresh native output/work directories')
    output.mkdir(parents=True)
    work.mkdir(parents=True)
    environment = {k: v for k, v in os.environ.items()
                   if not any(x in k.upper() for x in ('TOKEN', 'SECRET', 'PASSWORD', 'CREDENTIAL'))}
    if rid == 'osx-arm64':
        build_macos_snippet(repository, output, work, version, rid, environment)
    for tool in selected if rid != 'osx-arm64' else ():
        project = repository / 'src/tools/dotnet' / PROJECTS[tool]
        subprocess.run(['dotnet', 'publish', str(project), '-c', 'Release', '-r', rid,
                        '--self-contained', 'true', '-p:PublishAot=true', '-p:PublishSingleFile=false',
                        '-p:DebugType=None', '-p:DebugSymbols=false', '-p:StripSymbols=true',
                        '-p:CopyOutputSymbolsToPublishDirectory=false',
                        '-p:Version=' + version, '--artifacts-path', str(work / tool),
                        '-o', str(output / tool / rid)], check=True, env=environment)
    if rid in source_refactor_rids(repository, commit):
        publisher = repository / 'src/tools/dotnet/refactoring/Publish-RefactorTool.ps1'
        environment['DOTNET_BUNDLE_EXTRACT_BASE_DIR'] = str(work / 'refactor-extract')
        subprocess.run(['pwsh', '-NoProfile', '-File', str(publisher), '-Version', version,
                        '-Destination', str(output / 'refactoring' / rid)], check=True, env=environment)
    if subprocess.check_output(['git', '-C', str(repository), 'status', '--porcelain', '--untracked-files=all']):
        raise ValueError('Source drift during native build')
    rows = [dict(path=p.relative_to(output).as_posix(), size=p.stat().st_size, sha256=digest(p))
            for p in sorted(output.rglob('*')) if p.is_file()]
    manifest = dict(schema='aicf-native-tools/1', source_commit=commit, version=version, rid=rid, files=rows)
    (output / 'native-tools.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


def collect(root, output, version, commit, refactor_output=None, *, runtimes=LEGACY_SNIPPET_RIDS, refactor_rids=()):
    """Require all native runners' exact source/version and hash every input."""
    # The caller's root may use an OS alias such as macOS /tmp -> /private/tmp.
    # Links inside the artifact boundary remain forbidden.
    root = root.resolve()
    missing = ('Missing native runtime artifacts for this run attempt; '
               'rerun all native jobs and the bundle build together')
    if not root.is_dir():
        raise ValueError(missing)
    if (bool(refactor_rids) != (refactor_output is not None) or not set(refactor_rids) <= set(runtimes)):
        raise ValueError('Inconsistent RefactorTool output or runtimes')
    seen = set()
    for directory in sorted(root.iterdir()):
        info = directory.lstat()
        if (not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode)
                or getattr(info, 'st_file_attributes', 0) & 0x400):
            raise ValueError('Expected one native artifact directory per runtime')
        # Inspect entries before traversing or reading them, including the manifest.
        members, pending = set(), [directory]
        while pending:
            for path in pending.pop().iterdir():
                info = path.lstat()
                if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                    raise ValueError('Native artifact contains a linked path')
                if stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                elif stat.S_ISREG(info.st_mode):
                    members.add(path)
                else:
                    raise ValueError('Native artifact member hash/type mismatch')
        manifest_path = directory / 'native-tools.json'
        if manifest_path not in members:
            raise ValueError('Native artifact manifest must be a regular file')
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        rid = manifest['rid']
        if (manifest['schema'] != 'aicf-native-tools/1' or manifest['source_commit'] != commit
                or manifest['version'] != version or rid not in runtimes or rid in seen):
            raise ValueError('Native artifact source/version/runtime mismatch')
        seen.add(rid)
        expected = {'native-tools.json'}
        tools = RUNTIMES[rid][2]
        if rid in refactor_rids:
            tools += ('refactoring',)
        for row in manifest['files']:
            name = row['path']
            parts = name.split('/')
            if (len(parts) < 3 or parts[0] not in tools or parts[1] != rid
                    or any(p in ('', '.', '..') for p in parts) or '\\' in name or ':' in name
                    or name in expected):
                raise ValueError('Invalid native artifact member')
            expected.add(name)
            path = directory / name
            if path not in members:
                raise ValueError('Native artifact member hash/type mismatch')
            raw = path.read_bytes()
            if len(raw) != row['size'] or hashlib.sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('Native artifact member hash/type mismatch')
            target = (refactor_output.joinpath(*parts[1:]) if parts[0] == 'refactoring'
                      else output / name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        actual = {p.relative_to(directory).as_posix() for p in members}
        if actual != expected:
            raise ValueError('Native artifact inventory mismatch')
        if rid in refactor_rids:
            prefix = f'refactoring/{rid}/'
            files = {name[len(prefix):] for name in actual if name.startswith(prefix)}
            binary = 'RefactorTool.exe' if rid == 'win-x64' else 'RefactorTool'
            if binary not in files:
                raise ValueError(f'Missing RefactorTool executable for {rid}')
            verify_notices_names(files - {binary})
    if seen != set(runtimes):
        raise ValueError(missing)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repository', 'output', 'work'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('version', 'commit'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--rid', choices=RUNTIMES, required=True)
    args = parser.parse_args()
    build(args.repository.resolve(), args.output.resolve(), args.work.resolve(), args.version, args.commit, args.rid)
