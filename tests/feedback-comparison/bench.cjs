'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { source, checks, controls, target, seedProbe } = require('./faults.cjs');
const { fixtures725 } = require('./cases.cjs');

// An input-format restriction for the controlled exercises, not a security sandbox.
// Only run reviewed answers or use an isolated execution environment.
const allowed = new Set((
  'if nameof checked unchecked new return UserId Room Open Enrol Find Reservation Seal TryMove Notice ' +
  'ToString ToUpperInvariant Select ToArray ToList Single First Last Skip Take SequenceEqual Count ' +
  'All Any OrderBy Contains Equal NotEqual True False NotNull Null Empty NotEmpty IsType IsAssignableFrom ' +
  'InRange Same NotSame DoesNotContain Collection StartsWith EndsWith Fail Equivalent StrictEqual ' +
  'NotStrictEqual NoNulls NotInRange Append ToHashSet AsEnumerable GetValueOrDefault IsNullOrWhiteSpace'
).split(' '));
function restricted(body) {
  if (typeof body !== 'string' || body.length > 4700 || body.includes('\0')) return 'invalid method size';
  const code = body.replace(/\/\/[^\r\n]*|\/\*[\s\S]*?\*\/|"(?:[^"\\\r\n]|\\.)*"|'(?:\\.|[^'\\\r\n])'/g, ' ');
  if (/[^\x09-\x0d\x20-\x7e]|[#$@\\\x22\x27]/.test(code) ||
      /\b(?:using|static|class|struct|interface|namespace|delegate|extern|unsafe|goto|for|while|do|dynamic|typeof|async|await|yield|lock|GetType|global|stackalloc|void|System|Microsoft|Console|Environment|Thread|Process|File|Directory|Task|Activator|Reflection|Witness|ContractTests|Record|Reached|Observations|ResetTrace|Insert)\b/.test(code)) {
    return 'use only ordinary C# statements, literals, the supplied API and xUnit';
  }
  let depth = 0;
  for (const ch of code) {
    if (ch === '{') depth++;
    if (ch === '}' && --depth < 0) return 'invalid braces';
  }
  if (depth) return 'invalid braces';
  const calls = code.matchAll(/\b([A-Za-z_]\w*)\s*(?:<\s*[A-Za-z0-9_.,?\[\] ]+\s*>)?\s*\(/g);
  for (const [, name] of calls) {
    if (!allowed.has(name)) return 'unsupported call ' + name;
  }
  if (/\)\s*(?:=>|\{)/.test(code.replace(/\bif\s*\([^\n{}]+\)/g, ''))) return 'no local functions';
  return null;
}

const project = path.join(__dirname, 'Bench.csproj.in');
function dotnet(cwd, args) {
  const r = spawnSync('dotnet', args, {
    cwd, encoding: 'utf8', windowsHide: true, timeout: 60000, maxBuffer: 1024 * 1024,
  });
  if (r.error) throw r.error;
  return { code: r.status, text: (r.stdout + '\n' + r.stderr).replaceAll(cwd + path.sep, '') };
}

// Call once per lane in a new output directory on the selected scratch volume.
function prepare(parent, offline) {
  const cwd = fs.mkdtempSync(path.join(fs.realpathSync(parent), 'fixture-'));
  fs.copyFileSync(project, path.join(cwd, 'Bench.csproj'));
  const r = dotnet(cwd, ['restore', 'Bench.csproj', '--source', fs.realpathSync(offline),
    '--disable-build-servers', '--nologo']);
  if (r.code !== 0) throw Error('restore failed ' + r.text.slice(-600));
  return cwd;
}

function execute(cwd, task, body, mode) {
  const denied = restricted(body);
  if (denied) return { ok: false, denied };
  if (!fs.readFileSync(path.join(cwd, 'Bench.csproj')).equals(fs.readFileSync(project))) throw Error('project changed');
  const files = source(task, mode, body);
  for (const [file, text] of Object.entries(files)) fs.writeFileSync(path.join(cwd, file), text);
  const report = path.join(cwd, 'out.trx');
  fs.rmSync(report, { force: true });
  const r = dotnet(cwd, ['test', 'Bench.csproj', '--no-restore', '--disable-build-servers',
    '--nologo', '--logger', 'trx;LogFileName=out.trx', '--results-directory', cwd, '-v', 'q']);
  if (!fs.existsSync(report)) {
    const errors = r.text.split(/\r?\n/).filter(line => /error CS\d+/.test(line));
    if (!errors.length) throw Error('no TRX ' + r.text.slice(-500));
    return { ok: false, build: false, diag: errors.slice(0, 4).join('\n').slice(0, 650) };
  }
  const xml = fs.readFileSync(report, 'utf8');
  const rows = Array.from(xml.matchAll(/<UnitTestResult\s[^>]*testName="([^"]+)"[^>]*outcome="([^"]+)"/g),
    m => [m[1].split('.').at(-1), m[2]]);
  const expected = checks(task, mode);
  const passed = outcome => rows.filter(row => row[1] === outcome).map(row => row[0]).sort();
  const good = passed('Passed');
  const bad = passed('Failed');
  if (rows.length !== expected.length || [...good, ...bad].sort().join() !== [...expected].sort().join() ||
      r.code !== (bad.length ? 1 : 0)) throw Error('incomplete test discovery or unexpected result');
  const result = { ok: !bad.length, build: true, tests: rows.length, good, bad };
  if (mode === 'common' && bad.length) {
    result.diag = xml.match(/<Message>([^<]*)<\/Message>/)?.[1].slice(0, 450) || 'test failed';
  }
  if (mode !== 'common') {
    const faults = expected.filter(name => !controls.includes(name));
    // A failed witness also prints the same text in the runner's aggregate log.
    const outcomes = Array.from(xml.matchAll(/<StdOut>FAULT=(\w+),(survived|assertion|exception):END<\/StdOut>/g));
    if (outcomes.map(m => m[1]).sort().join() !== faults.sort().join() ||
        outcomes.some(m => (m[2] === 'assertion') !== good.includes(m[1]))) throw Error('fault evidence mismatch');
    result.survived = outcomes.filter(m => m[2] === 'survived').map(m => m[1]).sort();
    result.exceptions = outcomes.filter(m => m[2] === 'exception').map(m => m[1]).sort();
  }
  if (mode !== 'common' && task === 'keys') {
    const values = xml.match(/<StdOut>OBS=([^<]*?):END<\/StdOut>/);
    if (!values) throw Error('missing observations');
    result.observed = values[1].split('|').filter(Boolean).map(v => {
      const [type, id, outcome] = v.split(',');
      return { type, value: Number(id), outcome };
    });
  }
  return result;
}

function valid(result) {
  return !!result?.build && controls.every(name => result.good.includes(name));
}

function completeGrade(task, result) {
  return valid(result) && fixtures725[task].mutations.every(name =>
    result.good.includes(name) || result.bad.includes(name));
}

function detected(task, result) {
  return completeGrade(task, result) ? fixtures725[task].mutations.filter(name => result.good.includes(name)) : [];
}

function repair(task, start, after, recheck, gate) {
  const { common, grade, probe } = start;
  const previous = detected(task, grade);
  const current = detected(task, after);
  const eligible = common.ok && completeGrade(task, grade) && valid(probe) &&
    probe.survived.includes(seedProbe[task]) && grade.bad.length === 1 && grade.survived.includes(target[task]);
  const removed = current.includes(target[task]);
  const probeClosed = valid(recheck) && recheck.good.includes(seedProbe[task]);
  const lost = completeGrade(task, grade) && completeGrade(task, after) ? previous.filter(name => !current.includes(name)) : null;
  const success = eligible && gate && removed && probeClosed && lost?.length === 0 && after.ok;
  return { eligible, removed, probeClosed, lost, success };
}

function naturalRepair(before, probe, after, recheck, gate) {
  const name = fixtures725.keys.dev;
  const eligible = valid(probe) && probe.survived.includes(name);
  const probeClosed = valid(recheck) && recheck.good.includes(name);
  const lost = completeGrade('keys', before) && completeGrade('keys', after)
    ? detected('keys', before).filter(x => !after.good.includes(x)) : null;
  return { eligible, probeClosed, lost, success: eligible && gate && probeClosed && !!after?.ok && lost?.length === 0 };
}

module.exports = { prepare, execute, restricted, valid, detected, repair, naturalRepair };
