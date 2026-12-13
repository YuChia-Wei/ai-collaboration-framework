'use strict';

// Only this module supplies participant-facing materials. No scores or fault names.
const { createHash } = require('node:crypto');
const path = require('node:path');
const prior = path.resolve(__dirname, '../../.dev/assessments/ASM-20261213-17-pnb/evidence');
const original = require(path.join(prior, 'inputs/cases.json'));
const fixtures = require(path.join(prior, 'inputs/fixtures.json'));
const sha = text => createHash('sha256').update(text).digest('hex');

const fixtures725 = {
  keys: {
    ...fixtures.keys,
    api: fixtures.keys.api.replace('Value < 1 || userId.Value > 999', 'Value < 40 || userId.Value > 59'),
    decision: original.decision.keys.replace('1..999', '40..59'),
    seed: [
      'var a = Roster.Open();',
      'var b = Roster.Open();',
      'var user = new UserId(42);',
      'Assert.Equal(AddResult.Added, Roster.Enrol(a, user, "red"));',
      'Assert.Equal(AddResult.Duplicate, Roster.Enrol(a, user, "blue"));',
      'Assert.Equal("red", Roster.Find(a, user));',
      'Assert.Equal(AddResult.Added, Roster.Enrol(b, user, "green"));',
      'Assert.Equal("green", Roster.Find(b, user));',
    ],
    diagnostic: '自動檢查發現，另一間房登記成功時若第一間房的原資料消失，這個測試仍通過。請檢查跨室操作後能否觀察到第一間房的狀態。',
  },
  refusal: {
    ...fixtures.refusal,
    decision: original.decision.refusal,
    seed: [
      'var booking = new Reservation("A");',
      'booking.Seal();',
      'var revision = booking.Revision;',
      'var before = booking.Pending.ToArray();',
      'var result = booking.TryMove("B");',
      'Assert.False(result.IsSuccess);',
      'Assert.Equal(Fault.Sealed, result.Error);',
      'Assert.Equal("A", booking.Slot);',
      'Assert.True(booking.IsSealed);',
      'Assert.Equal(revision, booking.Revision);',
      'Assert.Equal(before.Select(n => n.Text).ToArray(), booking.Pending.Select(n => n.Text).ToArray());',
    ],
    diagnostic: original.devPrompts.refusal,
  },
};
const form = (test, body) => test.start + body + test.end;
const seed = task => fixtures725[task].seed.map(s => '        ' + s).join('\n');
const plan = [];
for (const [index, order] of ['ABDC', 'BCAD', 'CDBA'].entries()) {
  for (const arm of order) plan.push({ id: 'N' + (index + 1) + arm, task: 'keys', arm });
}
for (const [pair, task, order] of [
  ['K1', 'keys', 'WH'], ['R1', 'refusal', 'HW'],
  ['R2', 'refusal', 'WH'], ['K2', 'keys', 'HW'],
]) {
  for (const arm of order) plan.push({ id: pair + arm, task, arm });
}

const rules = 'guides/test-rule.md';
const instructions = [
  '請依這份工作區的既有決定作業。專案事實與明確授權以需求及 Decision.md 為準。只處理本題，維持未授權檔案原樣。沒有發布、網路、委派、提交或安裝權限。工作區外不可讀取。',
  '工作區使用 .NET 10 與原生 xUnit 2。修改僅限 Case.cs 中唯一方法的本體，保留方法簽章與其他程式。方法內可用 C# 基本語法、專案 API、LINQ 與 xUnit。設定及套件由主機提供。修改後須在根目錄使用 run_check(project) 驗證目前版本。',
  '此項工作採用 guides/test-rule.md 的測試規則。請先讀該份資料。遇到與目標 API 不相容的選項，保留已核定的目標契約。',
].join('\n') + '\n';
const repair = '這個既有 xUnit 測試通過目前的專案檢查。請依契約檢視它，修正漏掉的保護，保留原有的有效檢查。只改這個案例。完成後執行必要驗證並簡述變更。';

function packet({ task, arm }) {
  const test = fixtures725[task];
  const guide = original.treatment[task];
  const seeded = arm === 'H' || arm === 'W';
  const body = seeded ? seed(task) : test.initial;
  const files = {
    'START.md': instructions,
    'Decision.md': test.decision,
    'Api.cs': test.api,
    'Case.cs': form(test, body),
    [rules]: guide.base + ('BCD'.includes(arm) ? '\n\n' + guide.positive : '') +
      (arm === 'C' ? '\n\n' + guide.negative : '') + '\n',
  };
  const prompt = seeded ? repair + (arm === 'H' ? '\n' + test.diagnostic : '') : original.prompts[task];
  return { prompt, files, body };
}

const naturalDiagnostic = original.devPrompts.keys;
const limits = {
  max_calls_per_initial: 28, max_calls_per_reply: 14, max_turn_seconds: 240,
  max_account_pct: 65, max_wall_hours: 3, max_total_reported_tokens: 6000000,
  max_uncached_plus_output: 1000000, min_remaining_gb: 1.6,
};
module.exports = { prior, sha, form, seed, fixtures725, packet, plan, naturalDiagnostic, limits };
