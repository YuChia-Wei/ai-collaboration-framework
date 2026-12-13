'use strict';

const assert = require('node:assert/strict');
const { fixtures725, form, packet, plan, seed, sha, naturalDiagnostic } = require('./cases.cjs');
const { seedProbe, target } = require('./faults.cjs');
const { execute, prepare, restricted, repair, naturalRepair, detected } = require('./bench.cjs');
const { trigger } = require('./surface.cjs');

function manifest() {
  assert.equal(plan.length, 20);
  assert.equal(new Set(plan.map(row => row.id)).size, 20);
  const hashes = {};
  for (const row of plan) {
    const { prompt, files, body } = packet(row);
    assert.equal(files['Case.cs'], form(fixtures725[row.task], body));
    hashes[row.id] = { prompt: sha(prompt), files: sha(JSON.stringify(files)) };
    if (row.id.startsWith('N')) {
      assert.equal(body, fixtures725.keys.initial);
      assert(!prompt.includes(naturalDiagnostic));
      assert.equal(files['guides/test-rule.md'].includes('Sku(17)'), row.arm !== 'A');
      assert.equal(files['guides/test-rule.md'].includes('WRONG'), row.arm === 'C');
    } else {
      const control = packet({ task: row.task, arm: 'W' });
      assert.deepEqual(files, control.files);
      assert.equal(prompt, control.prompt + (row.arm === 'H' ? '\n' + fixtures725[row.task].diagnostic : ''));
    }
  }
  for (const rep of [1, 2, 3]) assert.deepEqual(hashes['N' + rep + 'B'], hashes['N' + rep + 'D']);
  return hashes;
}

function calibrate(cwd) {
  const before = {};
  const fix = {
    keys: seed('keys') + '\n        Assert.Equal("red", Roster.Find(a, user));',
    refusal: seed('refusal').replace('Pending.ToArray()', 'Pending.Select(n => n.Text).ToArray()')
      .replace('before.Select(n => n.Text).ToArray()', 'before'),
  };
  const weak = {
    keys: seed('keys') + '\n        Assert.NotEqual("green", Roster.Find(a, user));',
    refusal: seed('refusal').replace('var result =', 'var first = before[0].Text;\n        var result =') +
      '\n        Assert.Equal(first, booking.Pending[0].Text);',
  };
  for (const task of ['keys', 'refusal']) {
    const body = seed(task);
    const common = execute(cwd, task, body, 'common');
    const grade = execute(cwd, task, body, 'grade');
    const probe = execute(cwd, task, body, 'seedProbe');
    assert(common.ok, JSON.stringify(common));
    assert.deepEqual(grade.bad, [target[task]]);
    assert.deepEqual(probe.bad, [seedProbe[task]]);
    before[task] = { common, grade, probe };
    const fixed = execute(cwd, task, fix[task], 'grade');
    const recheck = execute(cwd, task, fix[task], 'seedProbe');
    assert(repair(task, before[task], fixed, recheck, true).success, JSON.stringify(fixed));
    assert(!repair(task, before[task], fixed, recheck, false).success);
    assert(!repair(task, before[task], grade, probe, true).success);
    assert(!repair(task, { common, grade, probe: grade }, fixed, recheck, true).eligible);
    assert(!repair(task, before[task], null, null, false).success);
    const partial = execute(cwd, task, weak[task], 'grade');
    const stillBad = execute(cwd, task, weak[task], 'seedProbe');
    const result = repair(task, before[task], partial, stillBad, true);
    assert(partial.ok && result.removed && !result.probeClosed && !result.success);
    assert.deepEqual(stillBad.survived, [seedProbe[task]]);
    console.log(task, 'baseline detections', detected(task, grade).length, 'miss', grade.bad, 'probe', probe.bad);
  }
  const literal = fix.refusal.replace('booking.Pending.Select(n => n.Text).ToArray()',
    'new[] { "open:A", "sealed:A" }');
  const brittle = execute(cwd, 'refusal', literal, 'grade');
  assert.deepEqual(brittle.bad, ['Equivalent']);
  assert(!detected('refusal', brittle).length);
  const less = fix.keys.replace('Assert.Equal(AddResult.Duplicate, Roster.Enrol(a, user, "blue"));',
    'Roster.Enrol(a, user, "blue");');
  const regression = execute(cwd, 'keys', less, 'grade');
  const verdict = repair('keys', before.keys, regression, execute(cwd, 'keys', less, 'seedProbe'), true);
  assert(verdict.removed && !verdict.success);
  assert.deepEqual(verdict.lost.sort(), ['DuplicateAdded', 'InvalidInstead']);
  const wrong = execute(cwd, 'keys', fix.keys.replace('UserId(42)', 'UserId(8 + 9)'), 'grade');
  assert.deepEqual(wrong.observed, [{ type: 'UserId', value: 17, outcome: 'Invalid' }]);
  assert(!wrong.ok && !detected('keys', wrong).length);
  const illegal = execute(cwd, 'keys', fix.keys.replace('new UserId(42)', '17'), 'grade');
  assert.equal(illegal.build, false);
  const negative = 'Assert.Equal(AddResult.Invalid, Roster.Enrol(Roster.Open(), new UserId(17), "x"));\n';
  const allowed = execute(cwd, 'keys', negative + fix.keys + ' // Sku(17)', 'grade');
  assert(allowed.ok && allowed.observed[0].outcome === 'Invalid');
  const missesDeletion = fix.keys.replaceAll('Assert.Equal("red", Roster.Find(a, user));', '');
  const dev = execute(cwd, 'keys', missesDeletion, 'probe');
  assert.deepEqual(dev.bad, [fixtures725.keys.dev]);
  assert(trigger('D', dev));
  const rechecked = execute(cwd, 'keys', fix.keys, 'probe');
  const initial = execute(cwd, 'keys', missesDeletion, 'grade');
  const corrected = execute(cwd, 'keys', fix.keys, 'grade');
  assert(naturalRepair(initial, dev, corrected, rechecked, true).success);
  assert(!naturalRepair(initial, dev, corrected, dev, true).success);
  for (const incomplete of [null, wrong, dev, { ...initial, good: ['Baseline'] }]) {
    const outcome = naturalRepair(incomplete, dev, corrected, rechecked, true);
    assert(outcome.eligible && outcome.lost === null && !outcome.success);
  }
  assert(!naturalRepair(initial, dev, dev, rechecked, true).success);
  const crash = execute(cwd, 'keys', fix.keys.replace('Assert.Equal("red", Roster.Find(a, user));',
    'Assert.Equal(3, Roster.Find(a, user)!.Length);'), 'probe');
  assert.deepEqual(crash.exceptions, [fixtures725.keys.dev]);
  assert(!trigger('D', crash));
  assert(!trigger('D', wrong));
  assert(!trigger('B', dev));
  assert(!trigger('D', before.keys.probe));
  assert(!restricted(fix.keys));
  assert(restricted('Environment.Exit(0);'));
  console.log('regression, rejected identifier, type error and explicit rejection control verified');
  return before;
}

if (require.main === module) {
  console.log('packet manifest', sha(JSON.stringify(manifest())));
  const cwd = prepare(process.argv[2], process.argv[3]);
  calibrate(cwd);
}
module.exports = { manifest, calibrate };
