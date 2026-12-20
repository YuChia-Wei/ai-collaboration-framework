'use strict';

// Replay the original four tests with one historical change at a time.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { tmpdir } = require('node:os');
const { spawnSync } = require('node:child_process');
const faults = require('./faults.json');
const expected = require('./baseline.json');

const control = fs.readFileSync(path.join(__dirname, 'control.cjs'), 'utf8');
const dir = fs.mkdtempSync(path.join(tmpdir(), 'club-registration-'));
const target = path.join(dir, 'trial.cjs');
function trial(name, code) {
  fs.writeFileSync(target, code);
  const result = spawnSync(process.execPath, ['--test', '--test-reporter=tap', target],
    { cwd: dir, encoding: 'utf8', windowsHide: true });
  if (result.error) throw result.error;
  const log = result.stdout.replaceAll('\r\n', '\n');
  const cases = [...log.matchAll(/^(not ok|ok) \d+ - (.+)$/gm)];
  const failures = cases.filter(m => m[1] === 'not ok').map(m => m[2]);
  assert.deepEqual(cases.map(m => m[2]), expected.tests, log + result.stderr);
  assert.deepEqual(failures, expected.failures[name], log);
  assert.equal(result.status, failures.length ? 1 : 0, log);
  for (const key of ['cancelled', 'skipped', 'todo']) assert.ok(log.includes('# ' + key + ' 0\n'), log);
  console.log(name + ': ' + failures.length + '/4 failed as recorded');
}

try {
  assert.deepEqual(Object.keys(expected.failures), ['control', ...Object.keys(faults), 'restored']);
  trial('control', control);
  for (const [name, [before, after]] of Object.entries(faults)) {
    assert.equal(control.split(before).length, 2, name);
    trial(name, control.replace(before, after));
  }
  trial('restored', control);
  assert.equal(fs.readFileSync(target, 'utf8'), control);
} finally {
  fs.rmSync(target, { force: true });
  fs.rmdirSync(dir);
}
