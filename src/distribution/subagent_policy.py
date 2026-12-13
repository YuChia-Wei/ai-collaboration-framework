"""Project-owned model policy; no model calls, installation or native-config writes.

Selection is a proposal for a caller-controlled invocation, not a budget enforcer.
Policy operations write only POLICY_PATH. The public dispatcher delegates explicit
resource operations to subagent_registry; neither writer edits the framework lock.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import tempfile

POLICY_PATH = '.ai/project/sub-agent-policy.json'
LIMIT = 256 * 1024
TIERS = ('routine', 'reasoning', 'premium')


class PolicyError(ValueError):
    pass


def require(value, message):
    if not value:
        raise PolicyError(message)


def pairs(rows):
    result = {}
    for key, value in rows:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')


def decode(raw):
    require(len(raw) <= LIMIT, 'policy document budget')
    def invalid(_):
        raise PolicyError('unsupported JSON scalar')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs,
                      parse_constant=invalid, parse_float=invalid)


def _initial_v1():
    """Published #487 preset. Keep historical values independent of later model updates."""
    return {'schema_version': 1, 'on_unavailable': 'stop',
            'tasks': {'inventory': 'routine', 'translation': 'routine', 'synthesis': 'routine',
                      'implementation': 'reasoning', 'semantic-review': 'reasoning',
                      'independent-review': 'reasoning'},
            'adapters': {
                'codex': {'routine': {'model': 'gpt-6-luna', 'effort': 'medium'},
                          'reasoning': {'model': 'gpt-6.1-sol', 'effort': 'medium'},
                          'premium': {'model': 'gpt-6-astra', 'effort': 'low'}},
                'claude': {'routine': {'model': 'haiku', 'effort': None},
                           'reasoning': {'model': 'sonnet', 'effort': 'medium'},
                           'premium': {'model': 'opus', 'effort': 'medium'}}},
            'extensions': {}}


def _visual_v2():
    """Published #625 preset, including the one shipped with 0.25.0."""
    policy = _initial_v1()
    policy['schema_version'] = 2
    policy['tasks']['general-reasoning'] = 'reasoning'
    policy['tasks']['visual-recognition'] = {'codex': 'visual', 'claude': 'reasoning'}
    policy['adapters']['codex']['reasoning'] = {'model': 'gpt-6.2-sol', 'effort': 'medium'}
    policy['adapters']['codex']['visual'] = {'model': 'gpt-6.1-terra', 'effort': 'medium'}
    return policy


BASELINES = {'initial-v1': _initial_v1, 'visual-v2': _visual_v2}


def defaults():
    """Explicit initialization proposal; never an implicit fallback for a missing file."""
    policy = _visual_v2()
    policy['adapters']['codex']['premium'] = {'model': 'gpt-6.3-astra', 'effort': 'medium'}
    return policy


def _tier_conflicts(adapter, tiers):
    by_model = {}
    for tier, choice in tiers.items():
        by_model.setdefault(choice['model'], []).append(tier)
    return [{'adapter': adapter, 'model': model, 'tiers': sorted(names)}
            for model, names in sorted(by_model.items()) if len(names) > 1]


def validate(value):
    require(type(value) is dict and set(value) == {
        'schema_version', 'on_unavailable', 'tasks', 'adapters', 'extensions'}, 'policy fields')
    version = value['schema_version']
    require(type(version) is int and version in (1, 2), 'policy version')
    require(value['on_unavailable'] == 'stop', 'parent fallback is unsupported')
    require(type(value['extensions']) is dict, 'extensions must be an object')
    adapters = value['adapters']
    require(type(adapters) is dict and set(adapters) == {'codex', 'claude'}, 'adapter closure')
    required_tiers = set(TIERS)
    for adapter, tiers in adapters.items():
        allowed_tiers = required_tiers | {'visual'} if version == 2 and adapter == 'codex' else required_tiers
        require(type(tiers) is dict and required_tiers <= set(tiers) <= allowed_tiers, 'tier closure')
        for tier, choice in tiers.items():
            require(type(choice) is dict and set(choice) == {'model', 'effort'}, 'choice fields')
            model, effort = choice['model'], choice['effort']
            require(type(model) is str and re.fullmatch(r'[a-zA-Z0-9_.:-]{1,128}', model), 'model identifier')
            require(model not in {'inherit', 'default', 'opusplan'}, 'implicit model selection denied')
            require(model.startswith('gpt-') if adapter == 'codex' else
                    model in {'haiku', 'sonnet', 'opus'} or model.startswith('claude-'), 'provider boundary')
            require(effort in ({'low', 'medium', 'high', 'xhigh', 'max', 'ultra'} if adapter == 'codex'
                               else {None, 'low', 'medium', 'high', 'max'}), 'unsupported effort')
            # Custom future IDs require owner classification; known premium families cannot be demoted.
            require(tier == 'premium' or not re.search(r'astra|opus', model, re.I), 'premium model in ordinary tier')
        require(not _tier_conflicts(adapter, tiers), 'tiers must use distinct models')
    require(type(value['tasks']) is dict and value['tasks'], 'task mapping required')
    for task, binding in value['tasks'].items():
        require(type(task) is str and re.fullmatch(r'[a-z][a-z0-9-]{0,63}', task), 'task name')
        if type(binding) is str:
            require(binding in required_tiers, 'task mapping')
        else:
            require(version == 2 and type(binding) is dict and set(binding) == set(adapters),
                    'task adapter mapping')
            for adapter, tier in binding.items():
                require(type(tier) is str and tier in adapters[adapter], 'task adapter tier')
    # A proposal must be readable after apply, including extension values.
    require(decode(encode(value)) == value, 'policy JSON round trip')
    return value


def direct(target, *, directory=False, missing=False):
    require(target.is_absolute() and '..' not in target.parts, 'absolute direct path required')
    for part in reversed((target, *target.parents)):
        parent = part.parent
        if parent != part and parent.is_dir():
            # Check every sibling, including aliases after an exact match. Only
            # names are needed here. Keep the fresh lstat below for the object.
            name = part.name
            folded = name.casefold()
            matches = [entry for entry in os.listdir(parent) if entry.casefold() == folded]
            require(matches in ([], [name]), 'policy path case collision')
        try:
            info = part.lstat()
        except FileNotFoundError:
            require(missing, 'required path missing')
            continue
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'linked policy path')
        if part != target or directory:
            require(stat.S_ISDIR(info.st_mode), 'policy ancestor must be directory')
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= LIMIT,
                    'policy file type or budget')


def location(project):
    root = Path(project)
    direct(root, directory=True)
    from .project_layout import resolve
    target = root / resolve(project) / 'sub-agent-policy.json'
    direct(target, missing=True)
    return target


def raw_read(target):
    direct(target, missing=True)
    if not target.exists():
        return None
    before = target.stat()
    with target.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(LIMIT + 1)
        after = os.fstat(stream.fileno())
    final = target.stat()
    signature = lambda row: (row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns, row.st_nlink)
    require(signature(before) == signature(opened) == signature(after) == signature(final), 'policy read drift')
    require(len(raw) <= LIMIT, 'policy document budget')
    return raw


def digest(raw):
    return None if raw is None else sha256(raw).hexdigest()


def inspect(project):
    target = location(project)
    raw = raw_read(target)
    return {'outcome': 'missing' if raw is None else 'inspected', 'changed': False,
            'path': target.relative_to(Path(project)).as_posix(), 'sha256': digest(raw),
            'policy': None if raw is None else validate(decode(raw)),
            'ownership': 'project', 'invocation_observed': False}


def _matching_preset(policy):
    # Equality identifies content only. A schema version or a familiar model ID
    # says nothing about whether a team intended to adopt a particular preset.
    return next((name for name, preset in BASELINES.items() if policy == preset()), None)


def installation_advice(project):
    """Bounded, non-authoritative output. Never echo project values or parser errors."""
    try:
        local = inspect(project)['policy']
    except (ValueError, OSError, TypeError, RecursionError, OverflowError):
        return {'status': 'unavailable',
                'next_action': 'Check the project policy path and contents with manage-sub-agents.py inspect.'}
    if local is None:
        return {'status': 'missing',
                'next_action': 'Review manage-sub-agents.py defaults before explicitly initializing a policy.'}
    latest = defaults()
    versions = {'schema_version': local['schema_version'], 'default_schema_version': latest['schema_version']}
    if local == latest:
        return {**versions, 'status': 'aligned',
                'next_action': 'Verify model availability, authorization and actual dispatch separately.'}
    preset = _matching_preset(local)
    return {**versions, 'status': 'different', 'matching_preset': preset,
            'missing_tasks': sorted(latest['tasks'].keys() - local['tasks'].keys()),
            'next_action': ('Review manage-sub-agents.py migration-plan before a separate policy apply.'
                            if preset else 'Review project choices. Use manage-sub-agents.py migration-plan '
                            'with a verified baseline_id or compare manually.')}


def native_defaults(policy):
    return {'codex': {'agents': {
        'default_subagent_model': policy['adapters']['codex']['routine']['model'],
        'default_subagent_reasoning_effort': policy['adapters']['codex']['routine']['effort']}},
        'claude': {'env': {'CLAUDE_CODE_SUBAGENT_MODEL': policy['adapters']['claude']['routine']['model']}}}


def plan(project, proposed):
    return _plan(project, inspect(project), proposed)


def _check_maintenance(project):
    # Interrupted installs can protect new inputs before publishing their lock.
    from . import installation_state as state
    reader = state._Reader()
    require(all(reader.locate(Path(project), name) is None for name in state.MARKERS),
            'installation maintenance active; finish recovery before changing policy')


def _check_policy_pin(project, path):
    # A project may have explicitly protected this file as an installation
    # input. The policy writer cannot update that pin or authorize its removal.
    from .installation_state import read_lock
    lock = read_lock(str(project))
    if lock:
        require(all(row['path'] != path for row in lock.document.get('project_inputs', [])),
                'policy is a protected project input; reconcile its installation pin first')


def _plan(project, current, proposed):
    _check_maintenance(project)
    validate(proposed)
    document = {'plan_version': 1, 'project_root': str(Path(project)), 'path': current['path'],
                'before_sha256': current['sha256'], 'after_sha256': digest(encode(proposed)),
                'proposed': deepcopy(proposed)}
    if document['before_sha256'] != document['after_sha256']:
        _check_policy_pin(project, current['path'])
    return {'outcome': 'planned', 'changed': False, 'plan': document,
            'plan_sha256': digest(encode(document)), 'native_settings_proposal': native_defaults(proposed)}


def migration_plan(project, baseline_id=None):
    """Review changes from a known preset, keeping each task and each model/effort pair atomic."""
    require(baseline_id is None or type(baseline_id) is str and baseline_id in BASELINES,
            'unknown policy baseline')
    current = inspect(project)
    local, latest = current['policy'], defaults()
    if local is None:
        return current
    if local == latest:
        return {'outcome': 'unchanged', 'changed': False, 'differences': []}
    matched = _matching_preset(local)
    if baseline_id is None:
        if not matched:
            return {'outcome': 'baseline-unavailable', 'changed': False,
                    'next_action': 'Verify the prior preset before supplying baseline_id, or compare manually.',
                    'supported_baselines': list(BASELINES)}
        baseline_id = matched
    baseline = BASELINES[baseline_id]()
    require(baseline['schema_version'] == local['schema_version'], 'policy baseline version mismatch')
    proposed = deepcopy(local)
    differences = []

    def consider(path, old, target, new):
        for key, incoming in sorted(new.items()):
            before = target.get(key)
            if before == incoming:
                continue
            # A locally removed task stays removed. A locally added task or
            # tier with the same name as an incoming addition wins as a unit.
            adopt = before == old.get(key)
            if adopt:
                target[key] = incoming
            differences.append({'path': path + '/' + key, 'local': before, 'default': incoming,
                                'action': 'propose' if adopt else 'keep-project'})

    consider('', baseline, proposed, {'schema_version': latest['schema_version']})
    consider('/tasks', baseline['tasks'], proposed['tasks'], latest['tasks'])
    for adapter, tiers in latest['adapters'].items():
        consider('/adapters/' + adapter, baseline['adapters'][adapter],
                 proposed['adapters'][adapter], tiers)
    report = {'baseline_id': baseline_id, 'matching_preset': matched, 'differences': differences}
    conflicts = [row for adapter, tiers in proposed['adapters'].items()
                 for row in _tier_conflicts(adapter, tiers)]
    if conflicts:
        return {**report, 'outcome': 'conflict', 'changed': False, 'conflicts': conflicts,
                'next_action': 'Review conflicting tiers and submit a complete policy with plan.'}
    # Bind the candidate to the same raw bytes used for the comparison. A
    # second inspect here could accidentally bless a concurrent replacement.
    result = (_plan(project, current, proposed) if proposed != local else
              {'outcome': 'unchanged', 'changed': False})
    return {**result, **report}


def apply(project, document, plan_sha256):
    from .project_layout import writer
    with writer(project):
        return _apply(project, document, plan_sha256)


def _apply(project, document, plan_sha256):
    require(type(document) is dict and set(document) == {
        'plan_version', 'project_root', 'path', 'before_sha256', 'after_sha256', 'proposed'}, 'plan fields')
    require(document['plan_version'] == 1 and document['path'] == location(project).relative_to(Path(project)).as_posix()
            and document['project_root'] == str(Path(project)), 'plan target')
    require(digest(encode(document)) == plan_sha256, 'plan changed')
    validate(document['proposed'])
    replacement = encode(document['proposed'])
    require(digest(replacement) == document['after_sha256'], 'plan content changed')
    target = location(project)
    _check_maintenance(project)
    # Validate all existing ancestors before creating only this policy's parent.
    target.parent.mkdir(parents=True, exist_ok=True)
    direct(target.parent, directory=True)
    guard = target.with_suffix('.json.writer')
    try:
        guard_fd = os.open(guard, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise PolicyError('policy writer active; preserve existing guard and reconcile its owner')
    temporary = None
    try:
        os.close(guard_fd)
        current = raw_read(target)
        if current == replacement:
            return {'outcome': 'unchanged', 'changed': False, 'sha256': digest(current)}
        require(digest(current) == document['before_sha256'], 'stale policy plan')
        _check_policy_pin(project, document['path'])
        fd, name = tempfile.mkstemp(prefix='.sub-agent-policy-', dir=target.parent)
        temporary = Path(name)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(replacement)
            stream.flush()
            os.fsync(stream.fileno())
        require(digest(raw_read(target)) == document['before_sha256'], 'policy changed before replacement')
        os.replace(temporary, target)
        temporary = None
        require(raw_read(target) == replacement, 'policy readback mismatch')
        return {'outcome': 'applied', 'changed': True, 'path': document['path'], 'sha256': digest(replacement),
                'native_settings_applied': False, 'invocation_observed': False}
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        guard.unlink()


def compare(baseline, local, candidate):
    validate(local)
    validate(candidate)
    if baseline is None:
        return {'outcome': 'baseline-unavailable', 'changed': False,
                'semantic_coverage': 'unknown', 'adoption': 'unknown', 'activation': 'unknown'}
    validate(baseline)
    missing = object()
    rows = []
    def visit(base, current, incoming, path=''):
        if all(type(v) is dict for v in (base, current, incoming)):
            for key in sorted(set(base) | set(current) | set(incoming)):
                visit(base.get(key, missing), current.get(key, missing), incoming.get(key, missing), path + '/' + key)
        elif current != base or incoming != base:
            disposition = ('same-change' if current == incoming else 'candidate-only' if current == base
                           else 'local-only' if incoming == base else 'conflict')
            rows.append({'path': path, 'difference': disposition,
                         'baseline': None if base is missing else base,
                         'local': None if current is missing else current,
                         'candidate': None if incoming is missing else incoming})
    visit(baseline, local, candidate)
    return {'outcome': 'compared', 'changed': False, 'differences': rows,
            'semantic_coverage': 'unknown', 'adoption': 'unknown', 'activation': 'unknown'}


def version_at_least(value, minimum):
    require(type(value) is str and re.fullmatch(r'\d+\.\d+\.\d+', value), 'runtime version required')
    return tuple(map(int, value.split('.'))) >= minimum


def resolve(policy, adapter, task, *, tier=None, authority_ref=None, observations=None, profile=None):
    validate(policy)
    require(adapter in policy['adapters'] and task in policy['tasks'], 'unknown adapter or task')
    binding = policy['tasks'][task]
    task_tier = binding[adapter] if type(binding) is dict else binding
    selected_tier = task_tier if tier is None else tier
    choices = policy['adapters'][adapter]
    require(type(selected_tier) is str and selected_tier in choices, 'unknown tier')
    if selected_tier == 'premium':
        require(type(authority_ref) is str and authority_ref.strip(), 'separate premium authorization required')
    choice = deepcopy(choices[selected_tier])
    # Profile is an explicit parsed configuration observation, not an arbitrary file lookup.
    if profile is not None:
        require(type(profile) is dict and set(profile) <= {'model', 'effort'}, 'profile observation fields')
        if adapter == 'codex':
            require(all(profile.get(k, choice[k]) == choice[k] for k in ('model', 'effort')),
                    'Codex profile overrides task selection; reconcile the project-owned profile')
    result = {'outcome': 'configured', 'changed': False, 'adapter': adapter, 'task': task,
              'tier': selected_tier, **choice, 'authority_ref': authority_ref,
              'authority_verified': False, 'availability': 'unknown', 'invocation_observed': False,
              'dispatch': {'model': choice['model']}}
    if adapter == 'codex':
        result['dispatch'].update({'model_reasoning_effort': choice['effort'], 'fork_turns': 'none'})
    elif choice['effort'] is not None:
        result['dispatch']['effort'] = choice['effort']
    result['requirements'] = ['Caller verifies authority and actual runtime selection before proceeding.']
    if adapter == 'claude' and choice['effort'] is None:
        result['requirements'].append('No effort override for Haiku; verify model capability, not parent effort.')
    if observations is not None:
        require(type(observations) is dict and set(observations) == {
            'adapter', 'runtime_version', 'models', 'forced_model', 'forced_effort'}, 'observation fields')
        require(observations['adapter'] == adapter, 'observation provider mismatch')
        require(observations['forced_model'] in (None, choice['model']), 'forced model conflicts with task')
        require(observations['forced_effort'] in (None, choice['effort']), 'forced effort conflicts with task')
        if adapter == 'claude':
            require(version_at_least(observations['runtime_version'], (2, 1, 251)), 'Claude invocation model override unsupported')
            if choice['effort'] is not None:
                require(version_at_least(observations['runtime_version'], (2, 1, 292)), 'Claude invocation effort override unsupported')
        require(type(observations['models']) is list, 'model observations required')
        matches = [m for m in observations['models'] if type(m) is dict and m.get('model') == choice['model']]
        require(len(matches) == 1, 'selected model unavailable or ambiguous')
        require(choice['effort'] is None or choice['effort'] in matches[0].get('efforts', []), 'selected effort unavailable')
        result.update(outcome='selected', availability='caller-observed')
    return result


def execute(request):
    require(type(request) is dict, 'request object required')
    operation = request.get('operation')
    if operation in {'layout-inspect', 'layout-plan', 'layout-apply'}:
        from .project_layout import execute as layout_execute
        return layout_execute(request)
    if operation in {'registry-inspect', 'registry-plan', 'registry-apply', 'role-compare', 'route-resolve'}:
        from .subagent_registry import execute as registry_execute
        return registry_execute(request)
    common = {'operation', 'engine', 'engine_root'}
    extras = {'defaults': set(), 'inspect': {'project_root'}, 'plan': {'project_root', 'proposed'},
              'migration-plan': {'project_root', 'baseline_id'},
              'apply': {'project_root', 'plan', 'plan_sha256'},
              'compare': {'baseline', 'local', 'candidate'},
              'resolve': {'project_root', 'adapter', 'task', 'tier', 'authority_ref', 'observations', 'profile'}}
    require(operation in extras and set(request) <= common | extras[operation], 'operation or request fields')
    if operation == 'defaults':
        proposal = defaults()
        return {'outcome': 'proposed', 'changed': False, 'policy': proposal,
                'native_settings_proposal': native_defaults(proposal)}
    if operation == 'inspect':
        return inspect(request['project_root'])
    if operation == 'plan':
        return plan(request['project_root'], request['proposed'])
    if operation == 'migration-plan':
        return migration_plan(request['project_root'], request.get('baseline_id'))
    if operation == 'apply':
        return apply(request['project_root'], request['plan'], request['plan_sha256'])
    if operation == 'compare':
        return compare(request['baseline'], request['local'], request['candidate'])
    current = inspect(request['project_root'])
    require(current['policy'] is not None, 'policy missing; explicitly initialize before delegation')
    return resolve(current['policy'], request['adapter'], request['task'],
                   **{k: request[k] for k in ('tier', 'authority_ref', 'observations', 'profile') if k in request})
