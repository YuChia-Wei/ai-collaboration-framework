"""One project-owned layout and explicit, pinned legacy relocation.

Migration is a resumable directory rename followed by exact registered rewrites
and an installation-owned lock transition. It does not adopt or activate roles.
External writers must be stopped; participating writers share installer exclusion.
"""
from contextlib import contextmanager
from copy import deepcopy
import os
from pathlib import Path
import stat
import tempfile

CANONICAL = '.ai/project'
LEGACY = '.ai/custom'
STANDALONE_PLAN = '.ai/local/project-layout-plan.json'
STANDALONE_COMPLETE = '.ai/local/project-layout-complete.json'


def resolve(project):
    from . import subagent_policy as p
    root = Path(project)
    p.direct(root, directory=True)
    for name in (CANONICAL, LEGACY):
        p.direct(root / name, directory=True, missing=True)
    old, new = (root / LEGACY).exists(), (root / CANONICAL).exists()
    p.require(not (old and new), 'ambiguous project layout: both roots exist')
    return LEGACY if old else CANONICAL


@contextmanager
def writer(project):
    from . import installation_state as s
    from .installation_io import Backend, Changes, IO
    from .maintenance_coordination import WriterLock
    root = Path(project)
    s._root(str(root))
    backend = Backend({'project': root}, {'declared_by': 'project-layout',
        'declaration_reference': 'explicit participating writer', 'failure_domain': 'process-termination'})
    io = IO(backend, s._Reader(), Changes())
    with WriterLock(io, root, allow_create=True) as held:
        yield held


def inventory(project, base):
    """Hash the entire direct tree, including empty directories and opaque files."""
    from . import subagent_policy as p
    from . import installation_state as s
    root, result = Path(project), []
    target = root / base
    p.direct(target, directory=True)
    pending = [target]
    total = 0
    while pending:
        current = pending.pop()
        names = list(current.iterdir())
        p.require(len({n.name.casefold() for n in names}) == len(names), 'layout case collision')
        for item in names:
            relative = item.relative_to(target).as_posix()
            s._relative(relative)
            info = item.lstat()
            p.require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                      'linked layout member')
            p.require(info.st_dev == target.stat().st_dev, 'layout volume boundary')
            if stat.S_ISDIR(info.st_mode):
                result.append({'path': relative, 'kind': 'directory'})
                pending.append(item)
            else:
                p.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                          and info.st_size <= s.LIMITS['file_bytes'], 'layout file type or budget')
                raw = item.read_bytes()
                after = item.stat()
                p.require((info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink) ==
                          (after.st_ino, after.st_size, after.st_mtime_ns, after.st_nlink), 'layout read drift')
                total += len(raw)
                result.append({'path': relative, 'kind': 'file', 'sha256': p.digest(raw), 'size': len(raw)})
        p.require(len(result) <= s.LIMITS['entries'] and total <= s.LIMITS['total_bytes'], 'layout tree budget')
    return sorted(result, key=lambda row: row['path'])


def inspect(project):
    from . import installation_state as s
    base = resolve(project)
    lock = s.read_lock(project)
    return {'outcome': 'inspected', 'changed': False, 'layout': base,
            'legacy': base == LEGACY, 'lock_sha256': None if lock is None else lock.sha256,
            'inventory': inventory(project, base) if (Path(project) / base).exists() else []}


def relocated(name):
    return CANONICAL + name[len(LEGACY):] if name.startswith(LEGACY + '/') else name


def read(project, name):
    from . import installation_state as s, catalog
    reader = s._Reader()
    root = s._root(str(project))
    target = reader.locate(root, name)
    return None if target is None else catalog.read_raw(reader, root, name, s.LIMITS['file_bytes'])


def _lock_transition(installed, before_tree, writes, engine):
    """Installation reader/serializer own relocation; selection and assets stay fixed."""
    from . import installation_state as s, catalog, subagent_policy as p
    from .data import json_bytes
    if installed is None:
        return None
    p.require(installed.document['lock_version'] == 2, 'legacy installation lock needs installation upgrade')
    before = installed.document
    after = deepcopy(before)
    replacements = {row['path']: row for row in writes}
    for binding in before['selection']['desired']['bindings']:
        s._check(all(not a['path'].startswith(LEGACY + '/') and a['path'] not in replacements
                     for a in binding['authorities']),
                 'layout-authority-conflict', 'Selected binding authority relocation requires a separately planned installation.',
                 outcome='conflict')
    original = {LEGACY + '/' + row['path']: row.get('sha256') for row in before_tree}
    for row in after['project_inputs']:
        if row['path'].startswith(LEGACY + '/'):
            p.require(original.get(row['path']) == row['sha256'], 'moved installation input drift')
            row['path'] = relocated(row['path'])
        if row['path'] in replacements:
            change = replacements[row['path']]
            p.require(row['sha256'] == change['before_sha256'], 'rewritten installation input drift')
            row['sha256'] = change['after_sha256']
    after['project_inputs'].sort(key=lambda row: row['path'])
    s._engine_shape(engine)
    p.require(tuple(row['path'] for row in engine['files']) == s.ENGINE_FILES, 'migration engine closure')
    after['engine'] = deepcopy(engine)
    raw = json_bytes(after)
    catalog.lock_bytes(raw)
    return {'path': s.LOCK_PATH, 'before_sha256': installed.sha256,
            'after_sha256': p.digest(raw), 'content': raw.decode('utf-8')}


def plan(project, engine):
    from . import installation_state as s, subagent_policy as p
    p.require(all(not (Path(project) / marker).exists() for marker in s.MARKERS), 'installation operation active')
    document = _plan(project, engine, s.read_lock(project))
    return {'outcome': 'planned', 'changed': False, 'plan': document, 'plan_sha256': p.digest(p.encode(document))}


def _plan(project, engine, installed, *, edits=()):
    from . import installation_state as s, subagent_policy as p, subagent_registry as r
    project = str(project)
    p.require(resolve(project) == LEGACY, 'legacy project layout required')
    p.require(not any((Path(project) / LEGACY / name).exists() for name in
                      ('sub-agent-policy.json.writer', 'sub-agent-registry.json.writer', 'skill-registry.json.writer')),
              'legacy subagent writer active; reconcile its owner')
    current_tree = inventory(project, LEGACY)
    before = {row['path']: row for row in current_tree}
    for edit in edits:  # Managed transition runs first; its explicit saved-selection edit follows the rename.
        name = edit['intent']['path']
        if name.startswith(LEGACY + '/'):
            relative = name[len(LEGACY) + 1:]
            if edit['after'] is None:
                before.pop(relative, None)
            else:
                before[relative] = {'path': relative, 'kind': 'file',
                                    'sha256': edit['after']['sha256'], 'size': edit['after']['size']}
    before = sorted(before.values(), key=lambda row: row['path'])
    registry, registry_sha256 = r.read_registry(project)
    _, managed = r.lock(project)
    managed = set(managed) | (set(installed.members) if installed else set())
    p.require(not any(name.startswith((LEGACY + '/', CANONICAL + '/')) for name in managed),
              'framework-managed project tree cannot be relocated')
    writes = []
    updated = deepcopy(registry)
    for rid, role in registry['roles'].items():
        for member, wanted in role['members'].items():
            name = LEGACY + '/sub-agents/' + rid + '/' + member
            raw = p.raw_read(r.at(project, name))
            p.require(p.digest(raw) == wanted and name not in managed and relocated(name) not in managed,
                      'registered authoring drift or managed collision')
            # Only registered UTF-8 authoring receives reference edits; binary members retain bytes.
            try:
                replacement = raw.decode('utf-8').replace(LEGACY + '/', CANONICAL + '/').encode('utf-8')
            except UnicodeDecodeError:
                replacement = raw
            updated['roles'][rid]['members'][member] = p.digest(replacement)
            if replacement != raw:
                writes.append({'path': relocated(name), 'before_sha256': wanted,
                               'after_sha256': p.digest(replacement), 'content': replacement.decode('utf-8')})
            for adapter, binding in role['projections'].items():
                if binding['source'] != member:
                    continue
                native = r.runtime(adapter, binding['runtime_id'])
                p.require(native not in managed, 'framework-managed native collision')
                p.require(p.raw_read(r.at(project, native)) == raw, 'registered native drift')
                r.check_projection(adapter, binding, replacement)
                if replacement != raw:
                    writes.append({'path': native, 'before_sha256': wanted,
                                   'after_sha256': p.digest(replacement), 'content': replacement.decode('utf-8')})
    if updated != registry:
        r.validate(updated)
        raw = p.encode(updated)
        writes.append({'path': CANONICAL + '/sub-agent-registry.json', 'before_sha256': registry_sha256,
                       'after_sha256': p.digest(raw), 'content': raw.decode('utf-8')})
    from .skill_registry import migration_writes
    writes.extend(migration_writes(project))
    for change in writes:
        name = change['path']
        p.require(name not in managed, 'managed migration collision')
        s.path_budget('plan', 'project', Path(project), name)
    for row in before:
        s.path_budget('plan', 'project', Path(project), LEGACY + '/' + row['path'])
        s.path_budget('plan', 'project', Path(project), CANONICAL + '/' + row['path'])
    if installed is not None:
        s._paths(sorted(managed | {row['path'] for row in writes}))
    lock = _lock_transition(installed, before, writes, engine)
    post = deepcopy(before)
    by_path = {row['path']: row for row in writes}
    for row in post:
        change = by_path.get(CANONICAL + '/' + row['path'])
        if change is not None:
            row.update(sha256=change['after_sha256'], size=len(change['content'].encode('utf-8')))
    return {'plan_version': 1, 'project_root': str(Path(project)), 'source': LEGACY,
            'destination': CANONICAL, 'before': before, 'after': post, 'writes': writes,
            'lock': lock, 'engine': deepcopy(engine)}


def _replace(project, row, temporary_parent=None):
    from . import subagent_policy as p
    target = Path(project) / row['path']
    p.require(p.digest(read(project, row['path'])) == row['before_sha256'], 'migration preimage changed')
    fd, name = tempfile.mkstemp(prefix='.layout-', dir=temporary_parent or target.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            if os.name == 'posix':
                os.fchmod(stream.fileno(), stat.S_IMODE(target.lstat().st_mode))
            stream.write(row['content'].encode('utf-8'))
            stream.flush()
            os.fsync(stream.fileno())
        p.require(p.digest(read(project, row['path'])) == row['before_sha256'], 'migration preimage changed')
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)
    p.require(p.digest(read(project, row['path'])) == row['after_sha256'], 'migration readback mismatch')


def _check_protected_rewrites(document, protected):
    from . import installation_state as s
    changed = {row['path'] for row in document['writes'] if row['before_sha256'] != row['after_sha256']}
    for row in protected:
        name = row['path']
        s._check(relocated(name) not in changed, 'layout-protected-conflict',
                 'Project layout migration would rewrite a protected input.', name, 'conflict')


def upgrade_plan(project, engine, installed, edits, protected):
    """Preview relocation against the exact intended intermediate installation."""
    document = _plan(project, engine, installed, edits=edits)
    _check_protected_rewrites(document, protected)
    return document


def _validate_format(document, engine):
    from . import subagent_policy as p, installation_state as s
    s._shape(document, {'plan_version', 'project_root', 'source', 'destination', 'before', 'after', 'writes', 'lock', 'engine'})
    p.require(type(document['plan_version']) is int and document['plan_version'] == 1
              and type(document['project_root']) is str and document['source'] == LEGACY
              and document['destination'] == CANONICAL and document['engine'] == engine,
              'retained project layout identity')
    s._engine_shape(engine)


def _validate_tree(document, managed):
    from . import subagent_policy as p, installation_state as s
    original = {}
    for row in s._array(document['before'], s.LIMITS['entries']):
        kind = row.get('kind') if type(row) is dict else None
        s._shape(row, {'path', 'kind'} | ({'size', 'sha256'} if kind == 'file' else set()))
        name = s._relative(row['path'])
        p.require(name not in original and kind in ('file', 'directory'), 'retained layout inventory')
        if kind == 'file':
            s._digest(row['sha256'])
            p.require(type(row['size']) is int and 0 <= row['size'] <= s.LIMITS['file_bytes'],
                      'retained layout size')
        original[name] = dict(row)
    after = deepcopy(original)
    names = set()
    prefixes = (CANONICAL + '/sub-agents/', CANONICAL + '/skills/', '.codex/agents/',
                '.claude/agents/', '.agents/skills/', '.claude/skills/')
    registries = {CANONICAL + '/sub-agent-registry.json', CANONICAL + '/skill-registry.json'}
    for row in s._array(document['writes'], s.LIMITS['entries']):
        s._shape(row, {'path', 'before_sha256', 'after_sha256', 'content'})
        name = s._relative(row['path'])
        p.require(name not in names and name not in managed
                  and (name in registries or name.startswith(prefixes)), 'retained layout write boundary')
        names.add(name)
        s._digest(row['before_sha256'])
        raw = row['content'].encode('utf-8')
        p.require(p.digest(raw) == row['after_sha256'], 'retained layout content')
        if name.startswith(CANONICAL + '/'):
            relative = name[len(CANONICAL) + 1:]
            p.require(original.get(relative, {}).get('sha256') == row['before_sha256'], 'retained layout preimage')
            after[relative].update(sha256=row['after_sha256'], size=len(raw))
    s._paths(sorted(set(managed) | names))
    p.require(document['before'] == [original[n] for n in sorted(original)]
              and document['after'] == [after[n] for n in sorted(after)], 'retained layout inventory order or delta')


def validate_upgrade(project, document, installed, engine, protected):
    """Bind the retained move and every write to the closed upgrade plan."""
    from . import subagent_policy as p
    _validate_format(document, engine)
    p.require(document['project_root'] == str(project), 'retained project layout identity')
    _validate_tree(document, installed.members)
    p.require(document['lock'] == _lock_transition(installed, document['before'], document['writes'], engine),
              'retained layout lock transition')
    _check_protected_rewrites(document, protected)


def _receipt_conflict(reason, action, path=STANDALONE_PLAN):
    from .installation_state import InstallationError
    return InstallationError('layout-receipt-conflict', reason, path, 'conflict',
                             'Preserve the receipts. ' + action)


@contextmanager
def _receipt_check(reason, action, path=STANDALONE_PLAN):
    """Keep the failure stage public and the underlying paths and data private."""
    try:
        yield
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        raise _receipt_conflict(reason, action, path) from exc


def _standalone_plan(project, accepted):
    from . import subagent_policy as p, installation_state as s
    with _receipt_check('The layout plan format, migration identity or engine pin cannot be verified.',
                        'Check the original bytes, plan version, source, destination and engine pin.'):
        document = s._document(accepted, STANDALONE_PLAN)
        _validate_format(document, document.get('engine'))
    if document['project_root'] != str(project):
        raise _receipt_conflict('The standalone layout plan is bound to a different project root.',
                                'Check for a rename, relocation or copied checkout. Verify the original root '
                                'and migration history with the owner before proceeding.')
    with _receipt_check('The retained layout inventory or rewrite evidence is inconsistent.',
                        'Compare the original inventory and registered rewrites with the accepted plan.'):
        _validate_tree(document, ())
    lock = document['lock']
    if lock is not None:
        with _receipt_check('The retained installation lock transition cannot be verified.',
                            'Check the original lock transition and engine against the migration records.'):
            s._shape(lock, {'path', 'before_sha256', 'after_sha256', 'content'})
            s._digest(lock['before_sha256'])
            p.require(lock['path'] == s.LOCK_PATH
                      and s._lock_bytes(lock['content'].encode('utf-8')).sha256 == lock['after_sha256'],
                      'invalid standalone layout lock transition')
    return document


def standalone_completion(project, reader, *, lockless):
    """Validate retained history. Only a lockless install relies on its exact after-state."""
    from . import subagent_policy as p, installation_state as s

    def control(name):
        with _receipt_check('A standalone layout receipt cannot be read safely.',
                            'Check file type, path aliases, permissions and read limits with the owner.', name):
            target = reader.locate(project, name)
            return None if target is None else reader.read(target, name, s.LIMITS['document_bytes'])

    accepted = control(STANDALONE_PLAN)
    completed = control(STANDALONE_COMPLETE)
    if accepted is None and completed is None:
        return None
    if accepted is None:
        raise _receipt_conflict('Standalone completion exists without the accepted layout plan.',
                                'Locate the original accepted plan and verify its provenance with the owner.')
    expected = p.digest(accepted)
    if completed is not None and completed != p.encode({'plan_sha256': expected}):
        raise _receipt_conflict('The completion receipt does not match the exact accepted plan bytes.',
                                'Compare the original pair and plan SHA-256. Do not regenerate either file.',
                                STANDALONE_COMPLETE)

    document = _standalone_plan(project, accepted)
    with _receipt_check('The current project layout conflicts with the standalone migration.',
                        'Inspect both project directories and any interrupted migration before retrying.',
                        CANONICAL):
        canonical = resolve(str(project)) == CANONICAL and (project / CANONICAL).is_dir()
        p.require(completed is None or canonical, 'standalone destination missing')
    if completed is None:
        raise s.InstallationError('layout-migration-pending',
                                  'An accepted standalone project layout migration is incomplete.',
                                  STANDALONE_PLAN, 'blocked',
                                  'Verify the original engine and resume the exact retained plan through '
                                  'manage-sub-agents layout-apply before installation.')
    if not lockless:
        return None
    if document['lock'] is not None:
        raise _receipt_conflict('The plan records an installation lock but the current project has none.',
                                'Reconcile the original installation and lock history before a clean install.',
                                s.LOCK_PATH)
    with _receipt_check('The lockless project no longer proves the completed layout and registered rewrites.',
                        'Compare current files with the recorded after-state and retain later owner edits.',
                        CANONICAL):
        verify_upgrade_state(project, document, complete=True)
    return expected


def verify_upgrade_state(project, document, *, complete):
    from . import subagent_policy as p
    actual = inventory(project, CANONICAL)
    current = {row['path']: row for row in actual}
    before = {row['path']: row for row in document['before']}
    after = {row['path']: row for row in document['after']}
    p.require(current.keys() == after.keys() and all(
        row == after[name] or (not complete and row == before[name]) for name, row in current.items()),
        'migrated layout drift')
    for row in document['writes']:
        actual_hash = p.digest(read(project, row['path']))
        p.require(actual_hash == row['after_sha256'] or (not complete and actual_hash == row['before_sha256']),
                  'migration resource drift')


def apply_upgrade(project, document, installed, held):
    """Finish an admitted installer operation using its retained plan and guard."""
    from . import subagent_policy as p, installation_state as s
    held.verify()
    base = resolve(project)
    lock = s.read_lock(str(project))
    final = document['lock']
    p.require(lock is not None and lock.sha256 in (installed.sha256, final['after_sha256']),
              'migration lock changed')
    io = held.io
    if base == LEGACY:
        p.require(lock.sha256 == installed.sha256 and _plan(project, document['engine'], installed) == document,
                  'upgrade layout differs from accepted preview')
        io.contained_volume(project, LEGACY)
        held.verify()
        io.backend.move(project / LEGACY, project / CANONICAL, replace=False)
        io.changes.record('project', CANONICAL)
        io.backend.flush_directory((project / CANONICAL).parent)

    complete = final['after_sha256'] != final['before_sha256'] and lock.sha256 == final['after_sha256']
    verify_upgrade_state(project, document, complete=complete)
    # The immutable installer marker authorizes this continuation. Temporary
    # fragments outside the tree cannot change its before/after inventory.
    for row in [*document['writes'], final]:
        held.verify()
        target = row['path']
        io.contained_volume(project, target)
        if p.digest(read(project, target)) != row['after_sha256']:
            _replace(project, row, project / '.ai/local')
            io.changes.record('project', target)
            io.backend.flush_directory((project / target).parent)
    verify_upgrade_state(project, document, complete=True)


def apply(project, document, plan_sha256, engine):
    from . import installation_state as s, subagent_policy as p, subagent_registry as r, catalog
    r.fields(document, 'plan_version project_root source destination before after writes lock engine')
    p.require(document['plan_version'] == 1 and document['project_root'] == str(Path(project))
              and document['source'] == LEGACY and document['destination'] == CANONICAL
              and document['engine'] == engine and p.digest(p.encode(document)) == plan_sha256, 'layout plan changed')
    # Reconstruct the complete proposal while old state exists. An attacker-supplied
    # digest does not grant a general-purpose writer or lock editing authority.
    base = resolve(project)
    if base == LEGACY:
        p.require(plan(project, engine)['plan'] == document, 'stale layout plan')
    receipt = Path(project) / STANDALONE_PLAN
    accepted = p.encode(document)
    read(project, STANDALONE_PLAN)
    if base == CANONICAL:
        p.require(read(project, STANDALONE_PLAN) == accepted, 'accepted migration plan missing or changed')
    completion_path = STANDALONE_COMPLETE
    completed_bytes = p.encode({'plan_sha256': plan_sha256})
    completed = read(project, completion_path)
    p.require(completed in (None, completed_bytes), 'different migration completion exists')
    writes = document['writes']
    lock = document['lock']
    for row in [*writes, *([] if lock is None else [lock])]:
        r.fields(row, 'path before_sha256 after_sha256 content')
        p.require(p.digest(row['content'].encode('utf-8')) == row['after_sha256'], 'migration bytes changed')
        p.require(row['path'].startswith(CANONICAL + '/') or
                  any(row['path'].startswith(prefix) for prefix in
                      ('.codex/agents/', '.claude/agents/', '.agents/skills/', '.claude/skills/')) or row['path'] == s.LOCK_PATH,
                  'migration write boundary')
    if lock is not None:
        catalog.lock_bytes(lock['content'].encode('utf-8'))
    written = []
    with writer(project) as held:
        try:
            p.require(resolve(project) == base, 'layout changed before exclusion')
            p.require(read(project, completion_path) == completed, 'migration completion changed before exclusion')
            if base == CANONICAL:
                p.require(read(project, STANDALONE_PLAN) == accepted,
                          'accepted migration plan changed before exclusion')
            p.require(all(not (Path(project) / marker).exists() for marker in s.MARKERS), 'installation operation active')
            actual_lock = s.read_lock(project)
            current_lock = None if actual_lock is None else actual_lock.sha256
            p.require(current_lock in ({None} if lock is None else {lock['before_sha256'], lock['after_sha256']}),
                      'framework lock changed')
            p.require(completed is None or lock is None or current_lock == lock['after_sha256'],
                      'completed migration lock drift')
            complete = completed is not None or (lock is not None
                       and lock['before_sha256'] != lock['after_sha256']
                       and current_lock == lock['after_sha256'])
            if base == LEGACY:
                p.require(inventory(project, LEGACY) == document['before'], 'layout contents changed')
            else:
                actual = inventory(project, CANONICAL)
                expected = deepcopy(document['before'])
                changes = {row['path'][len(CANONICAL) + 1:]: row for row in writes if row['path'].startswith(CANONICAL + '/')}
                for row in expected:
                    change = changes.get(row['path'])
                    if change and next((a for a in actual if a['path'] == row['path']), None) != row:
                        row.update(sha256=change['after_sha256'], size=len(change['content'].encode('utf-8')))
                p.require(actual == (document['after'] if complete else expected), 'migrated layout drift')
            for row in writes:
                name = row['path'] if base == CANONICAL else row['path'].replace(CANONICAL + '/', LEGACY + '/', 1)
                actual = p.digest(p.raw_read(r.at(project, name)))
                p.require(actual == row['after_sha256'] if complete else
                          actual in (row['before_sha256'], row['after_sha256']), 'migration resource drift')
                p.require(actual_lock is None or row['path'] not in actual_lock.members, 'managed migration collision')
            if base == LEGACY:
                p.require(plan(project, engine)['plan'] == document, 'stale layout plan after exclusion')
                if receipt.exists():
                    p.require(read(project, STANDALONE_PLAN) == accepted, 'different accepted migration plan exists')
                else:
                    # Keep the accepted proposal outside the renamed tree. Resume
                    # never accepts arbitrary new content after the rename.
                    with receipt.open('xb') as stream:
                        stream.write(accepted)
                        stream.flush()
                        os.fsync(stream.fileno())
                    written.append(STANDALONE_PLAN)
                held.verify()
                p.require(resolve(project) == LEGACY, 'destination appeared')
                os.rename(Path(project) / LEGACY, Path(project) / CANONICAL)
                written.append(CANONICAL)
            for row in [*writes, *([] if lock is None else [lock])]:
                held.verify()
                p.require(resolve(project) == CANONICAL, 'legacy root reappeared')
                if p.digest(read(project, row['path'])) == row['after_sha256']:
                    continue
                _replace(project, row)
                written.append(row['path'])
            p.require(inventory(project, CANONICAL) == document['after'], 'final layout drift')
            if completed is None:
                with (Path(project) / completion_path).open('xb') as stream:
                    stream.write(completed_bytes)
                    stream.flush()
                    os.fsync(stream.fileno())
                written.append(completion_path)
            return {'outcome': 'applied' if written else 'unchanged', 'changed': bool(written),
                    'written': written, 'layout': CANONICAL, 'runtime_activation': 'unknown'}
        except (ValueError, OSError) as exc:
            if not written:
                raise
            return {'outcome': 'interrupted', 'changed': True, 'written': written, 'reason': str(exc),
                    'recovery': 'Preserve the accepted plan and inspect before resuming it.'}


def execute(request):
    from . import subagent_policy as p
    operation = request['operation']
    extras = {'layout-inspect': set(), 'layout-plan': set(), 'layout-apply': {'plan', 'plan_sha256'}}
    p.require(operation in extras and set(request) <= extras[operation] |
              {'operation', 'project_root', 'engine', 'engine_root'}, 'layout request')
    root = request['project_root']
    if operation == 'layout-inspect':
        return inspect(root)
    if operation == 'layout-plan':
        return plan(root, request['engine'])
    return apply(root, request['plan'], request['plan_sha256'], request['engine'])
