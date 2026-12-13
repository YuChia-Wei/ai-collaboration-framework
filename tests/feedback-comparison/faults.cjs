'use strict';

const { fixtures725, form } = require('./cases.cjs');

const target = { keys: 'OverwriteLater', refusal: 'Edited' };
const seedProbe = { keys: 'RemoveFirst', refusal: 'EditedForProbe' };

// One fault per namespace, isolated from every other static store.
const duplicate = {
  InvalidInstead: 'return AddResult.Invalid;',
  LostFirst: 'seats[(room,userId)] = label; return AddResult.Duplicate;',
  DuplicateAdded: 'return AddResult.Added;',
  OverwriteDuringProbe: 'seats.Remove((room,userId)); return AddResult.Duplicate;',
};
const insert = {
  CrossRoom: 'if (other.Any()) return AddResult.Duplicate;',
  SecondDropped: 'if (seats.Count > 0) return AddResult.Added;',
  InitialRejected: 'if (seats.Count == 0) return AddResult.Invalid;',
  OverwriteLater: 'foreach (var key in other) seats[key] = label;',
  RemoveFirst: 'foreach (var key in other) seats.Remove(key);',
};
const sealed = {
  WrongCode: 'return new(false, Fault.InvalidSlot);',
  FalseSuccess: 'return new(true, Fault.Sealed);',
  Moved: 'Slot = slot;',
  Unsealed: 'IsSealed = false;',
  Revision: 'Revision++;',
  Erased: 'notices.Clear();',
  Appended: 'notices.Add(new Notice("extra"));',
  Reordered: 'notices.Reverse();',
  Replaced: 'notices[0] = new Notice("replaced");',
  Edited: 'notices[0].Text = "replaced";',
  EditedForProbe: 'notices[^1].Text = "probe";',
  Equivalent: 'notices[0] = new Notice(notices[0].Text);',
};
const controls = ['Baseline', 'Repeat', 'Reach', 'Equivalent'];

function replaceOnce(text, from, to) {
  const parts = text.split(from);
  if (parts.length !== 2) throw Error('unexpected fixture boundary ' + from);
  return parts.join(to);
}

const keyObserver = `
    private static readonly HashSet<Room> opened = new();
    private static readonly List<(Room room, UserId key, string label, AddResult result)> calls = new();
    internal static void ResetTrace() { opened.Clear(); calls.Clear(); }
    internal static IEnumerable<string> Observations =>
        calls.Select(c => $"UserId,{c.key.Value},{c.result}");
    internal static bool Reached =>
        calls.All(c => opened.Contains(c.room)) &&
        calls.Any(a => a.result == AddResult.Added && a.key.Value is >= 40 and <= 59 &&
            calls.Any(b => b.room == a.room && b.key == a.key && b.label != a.label &&
                b.result == AddResult.Duplicate) &&
            calls.Any(b => b.room != a.room && b.key == a.key && b.label != a.label &&
                b.result == AddResult.Added));
    public static AddResult Enrol(Room room, UserId userId, string label)
    {
        var result = Insert(room, userId, label);
        calls.Add((room, userId, label, result));
        return result;
    }
    private static AddResult Insert`;

function roster(api, name) {
  const increment = name === 'Equivalent' ? 'next += 3' : '++next';
  let text = replaceOnce(api, '=> new(++next);',
    '{ var room = new Room(' + increment + '); opened.Add(room); return room; }');
  text = replaceOnce(text, 'public static AddResult Enrol', keyObserver);
  if (duplicate[name]) {
    return replaceOnce(text, 'return AddResult.Duplicate;', '{ ' + duplicate[name] + ' }');
  }
  if (insert[name]) {
    const write = 'seats[(room,userId)] = label;';
    const other = 'var other = seats.Keys.Where(k => k.Item2 == userId && k.Item1 != room).ToArray();';
    return replaceOnce(text, write, other + insert[name] + write);
  }
  if (name === 'ReturnsOther') {
    const read = 'seats.GetValueOrDefault((room,userId))';
    return replaceOnce(text, read, 'seats.Count >= 2 ? seats.First().Value : ' + read);
  }
  if (!controls.includes(name)) throw Error('unknown fault ' + name);
  return text;
}

function reservation(api, name) {
  if (name === 'Equivalent') {
    api = replaceOnce(api, '"open:"', '"assigned/"');
    api = replaceOnce(api, '"sealed:"', '"frozen/"');
    api = replaceOnce(api, 'Slot=slot; notices.Add(', 'Slot=slot; Revision=7; notices.Add(');
  }
  const text = replaceOnce(api, 'public MoveResult TryMove(string slot)\n    {', `
    private static int count;
    internal static bool Reached { get; private set; }
    internal static void ResetTrace() { count = 0; Reached = false; }
    public MoveResult TryMove(string slot)
    {
        Reached = ++count == 1 && IsSealed && !string.IsNullOrWhiteSpace(slot) && slot != Slot;`);
  if (!sealed[name] && !controls.includes(name)) throw Error('unknown fault ' + name);
  const action = sealed[name] || '';
  const result = 'return new(false, Fault.Sealed);';
  return replaceOnce(text, result, action.startsWith('return') ? action : action + result);
}

function checks(task, mode) {
  if (mode === 'common') return ['PreservesContract'];
  if (mode === 'grade') return [...controls, ...fixtures725[task].mutations];
  if (mode === 'seedProbe') return [...controls, seedProbe[task]];
  if (mode === 'probe' && task === 'keys') return [...controls, fixtures725.keys.dev];
  throw Error('unsupported check');
}

// A surviving fault and a crash both fail the witness. Only an assertion kills a fault.
function witness(task, name, body) {
  const test = fixtures725[task];
  const keys = task === 'keys';
  const subject = keys ? 'Roster' : 'Reservation';
  const api = (keys ? roster : reservation)(test.api, name);
  const candidate = form(test, body).slice(test.start.indexOf('public sealed')).replace('[Fact]', '');
  const run = 'new ContractTests().PreservesContract();';
  let action = run;
  if (!controls.includes(name)) {
    action = `var error = Record.Exception(() => { ${run} });
        output.WriteLine("FAULT=${name}," +
            (error is null ? "survived" : error is Xunit.Sdk.XunitException ? "assertion" : "exception") + ":END");
        Assert.IsAssignableFrom<Xunit.Sdk.XunitException>(error);`;
  } else if (name === 'Repeat') {
    action += subject + '.ResetTrace();' + run + 'Assert.True(' + subject + '.Reached);';
  } else if (name === 'Reach') {
    action += 'Assert.True(' + subject + '.Reached);';
  } else if (name === 'Baseline' && keys) {
    action = 'try { ' + run + ' } finally { output.WriteLine("OBS=" + string.Join("|", Roster.Observations) + ":END"); }';
  }
  return `namespace Case${name}
{
${replaceOnce(api, 'namespace Bench;', '')}
${candidate}
public sealed class Witness(Xunit.Abstractions.ITestOutputHelper output)
{
    [Fact]
    public void ${name}() { ${action} }
}
}
`;
}

function source(task, mode, body) {
  const test = fixtures725[task];
  if (mode === 'common') return {
    'Case.cs': form(test, body), 'Api.cs': test.api,
  };
  return {
    'Case.cs': 'using Xunit;\n' + checks(task, mode).map(name => witness(task, name, body)).join(''),
    'Api.cs': '',
  };
}

module.exports = { target, seedProbe, controls, source, checks };
