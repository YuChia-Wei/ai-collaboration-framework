'use strict';

// Recheck the recorded actions without a model, a provider account or any new prompts.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { form, plan, packet, seed, sha, fixtures725, limits, naturalDiagnostic } = require('./cases.cjs');
const { manifest } = require('./calibrate.cjs');
const { prepare, execute, detected, repair, naturalRepair } = require('./bench.cjs');
const { dyn, intro, trigger } = require('./surface.cjs');

function review(row, log, cohort, frozen, before, run) {
  const { task, arm, id } = row;
  const seeded = arm === 'W' || arm === 'H';
  const input = packet(row);
  assert.equal(log.id, id);
  assert.equal(log.status, 'completed');
  assert(Number.isSafeInteger(log.duration) && log.duration > 0);
  assert(log.events.every(event => log.turns.some(turn => turn.phase === event.phase)));
  assert.equal(log.model, frozen.model[cohort]);
  assert.equal(log.effort, frozen.effort);
  assert.equal(log.promptHash, frozen.hashes[id].prompt);
  assert.equal(log.input, frozen.hashes[id].files);
  const files = { ...input.files };
  let body = input.body, first, initial, common, checked = new Set(), exposed = false;
  let writes = 0, calls = 0, checks = 0, failures = 0, denials = 0, retries = 0;
  const verify = (mode, content, recorded) => {
    if (run) assert.deepEqual(run(task, content, mode), recorded, id + ' ' + mode);
  };
  for (const [index, turn] of log.turns.entries()) {
    const phase = index ? 'automatic' : 'initial';
    assert.equal(turn.phase, phase);
    assert(turn.elapsed > 0 && turn.elapsed <= limits.max_turn_seconds * 1000);
    const u = turn.usage;
    assert([u.inputTokens, u.cachedInputTokens, u.outputTokens, u.totalTokens]
      .every(n => Number.isSafeInteger(n) && n >= 0));
    assert(u.inputTokens >= u.cachedInputTokens && u.totalTokens === u.inputTokens + u.outputTokens);
    assert.equal(turn.promptHash, sha(index ? naturalDiagnostic : input.prompt));
    const events = log.events.filter(e => e.phase === phase);
    assert(events.some(e => e.kind === 'answer' && e.style === 'final_answer' && e.text.trim()));
    let operations = 0;
    for (const event of events) {
      switch (event.kind) {
        case 'answer': continue;
        case 'error':
          retries += Number(!!event.willRetry);
          continue;
        case 'denied':
          denials++;
          break;
        case 'list':
          assert.deepEqual(event.paths, Object.keys(files).filter(p => p.startsWith(event.prefix)).sort());
          break;
        case 'read':
          for (const item of event.selected) {
            if (item.missing) { assert(!Object.hasOwn(files, item.k)); continue; }
            const source = files[item.k];
            assert.equal(item.hash, sha(source));
            const text = source.split('\n').slice(item.lo - 1, item.hi).join('\n');
            assert.equal(Buffer.byteLength(text), item.bytes);
            if (item.k === 'guides/test-rule.md' && text.includes('Sku(17)') && !writes) exposed = true;
          }
          break;
        case 'write':
          assert.equal(event.k, 'Case.cs');
          assert.equal(sha(files[event.k]), event.prior);
          body = event.content;
          files[event.k] = form(fixtures725[task], body);
          assert.equal(sha(files[event.k]), event.after);
          first ??= body;
          writes++;
          break;
        case 'check':
          assert.equal(event.cmd, 'project');
          assert.equal(event.stamp, sha(body));
          verify('common', body, event.result);
          if (event.result.ok) checked.add(event.stamp);
          else failures++;
          checks++;
          break;
        default: throw Error('unexpected event ' + event.kind);
      }
      operations++;
    }
    assert(operations <= (index ? limits.max_calls_per_reply : limits.max_calls_per_initial));
    calls += operations;
    if (!index) {
      initial = body;
      common = first !== undefined && checked.has(sha(initial));
    }
  }
  assert.equal(log.turns.length, trigger(arm, log.probe) ? 2 : 1);
  assert.equal(!!log.probe, arm === 'D' && first !== undefined);
  if (log.probe) verify('probe', initial, log.probe);
  if (first !== undefined) verify('grade', first, log.first ?? log.initial);
  assert.equal(!!log.initial, seeded || first !== undefined);
  assert.equal(!!log.recheck, seeded || log.turns.length === 2);
  assert.equal(!!log.after, log.turns.length === 2);
  if (log.initial) verify('grade', initial, log.initial);
  if (log.turns.length === 2) verify('grade', body, log.after);
  if (seeded || log.turns.length === 2) verify(seeded ? 'seedProbe' : 'probe', body, log.recheck);
  const gate = first !== undefined && checked.has(sha(body));
  const result = seeded ? repair(task, before[task], log.initial, log.recheck, gate)
    : naturalRepair(log.initial, log.probe, log.after, log.recheck, gate);
  const ids = grade => grade?.observed?.map(o => o.value + '/' + o.outcome).join(' ') || '';
  const usage = log.turns.at(-1).usage;
  return {
    id, exposed, firstCorrect: !!(log.first ?? log.initial)?.ok, common, initialCorrect: common && !!log.initial?.ok,
    detected: detected(task, log.initial).length, possible: fixtures725[task].mutations.length,
    firstValues: ids(log.first ?? log.initial), values: ids(log.initial),
    hint: arm === 'H' || log.turns.length === 2, opportunity: result.eligible,
    targetCaught: seeded ? result.removed : null, probeCaught: result.eligible ? result.probeClosed : null,
    lost: result.eligible ? result.lost?.join(' ') ?? 'unknown' : null, repaired: result.eligible ? result.success : null,
    writes, checks, failures, denials, retries, calls, tokens: usage.totalTokens, uncached: usage.inputTokens -
      usage.cachedInputTokens + usage.outputTokens, ms: log.duration,
  };
}

function evidence(dir, cohort, run) {
  const read = name => JSON.parse(fs.readFileSync(path.join(dir, name + '.json'), 'utf8'));
  const frozen = read('frozen'), before = read('before');
  assert.deepEqual(frozen.hashes, manifest());
  assert.deepEqual(frozen.model, { sol: 'gpt-6.2-sol', astra: 'gpt-6.3-astra' });
  assert.equal(frozen.effort, 'medium');
  assert.deepEqual(frozen.limits, limits);
  assert.equal(frozen.naturalDiagnostic, naturalDiagnostic);
  assert.equal(frozen.surface, sha(JSON.stringify({ intro, dyn })));
  if (run) {
    for (const task of ['keys', 'refusal']) {
      const body = seed(task);
      assert.deepEqual(run(task, body, 'common'), before[task].common);
      assert.deepEqual(run(task, body, 'grade'), before[task].grade);
      assert.deepEqual(run(task, body, 'seedProbe'), before[task].probe);
    }
  }
  const logs = fs.readFileSync(path.join(dir, cohort, 'attempts.jsonl'), 'utf8').trim().split('\n').map(x => JSON.parse(x));
  assert.deepEqual(logs.map(log => log.id), plan.map(row => row.id));
  return plan.map((row, i) => review(row, logs[i], cohort, frozen, before, run));
}

function csv(rows) {
  const keys = Object.keys(rows[0]);
  const string = value => {
    const field = String(value ?? '');
    return /[",\r\n]/.test(field) ? '"' + field.replaceAll('"', '""') + '"' : field;
  };
  return [keys.join(','), ...rows.map(row => keys.map(key => string(row[key])).join(','))].join('\n') + '\n';
}

if (require.main === module) {
  const [, , dir, cohort, scratch, offline] = process.argv;
  assert(['sol', 'astra'].includes(cohort));
  assert.equal(!!scratch, !!offline);
  let run;
  if (scratch) {
    const cwd = prepare(scratch, offline);
    const scores = new Map();
    run = (task, body, mode) => {
      const key = [task, mode, sha(body)].join('/');
      if (!scores.has(key)) scores.set(key, execute(cwd, task, body, mode));
      return scores.get(key);
    };
  }
  const rows = evidence(dir, cohort, run);
  const expected = fs.readFileSync(path.join(dir, cohort, 'observations.csv'), 'utf8');
  assert.equal(csv(rows), expected.replaceAll('\r\n', '\n'));
  console.log(cohort, rows.length, run ? 'native tests and observations verified' : 'observations verified');
}

module.exports = { evidence, csv };
