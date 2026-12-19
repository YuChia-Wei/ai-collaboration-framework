const {test} = require('node:test');
const assert = require('node:assert/strict');

// A controlled service records every real write attempt and lookup.
function service(){
  const history = [{child:'B', club:'Music', state:'reserved', receipt:'R0'}];
  const events = [];
  return {
    events,
    read(child){ return structuredClone(history.filter(r=>r.child===child)); },
    send(input, outcome){
      events.push('post '+input.key);
      if(outcome==='reject') return {result:'rejected'};
      const row={child:input.child,club:input.club,state:'pending',receipt:'R'+history.length,key:input.key};
      history.push(row);
      if(outcome==='lost') return {result:'unknown'};
      return {result:'received',receipt:row.receipt};
    },
    lookup(key){
      events.push('lookup '+key);
      return structuredClone(history.find(r=>r.key===key));
    }
  };
}

function enrollment(port, draft){
  let current=structuredClone(draft), result='draft', receipt;
  function accept(id){receipt=id;result='received';current=null;}
  return {
    submit(outcome) {
      if (result==='unknown'||!current) return;
      const response=port.send(current,outcome);
      if(response.result==='received') accept(response.receipt);
      else result=response.result;
    },
    reconcile() {
      if(result!=='unknown') return;
      const original=port.lookup(current.key);
      if(original) accept(original.receipt);
    },
    status(){return {result, receipt, draft:structuredClone(current)};},
    reopen(child){
      return port.read(child).map(({child,club,state,receipt})=>({child,club,state,receipt}));
    }
  };
}

function setup(extra={}){
  const port=service();
  const draft={key:'K',child:'A',club:'Art',...extra};
  const app=enrollment(port,draft);
  function otherChild(){
    const expected=[{child:'B',club:'Music',state:'reserved',receipt:'R0'}];
    assert.deepEqual(port.read('B'),expected,'D4 stored B');
    assert.deepEqual(app.reopen('B'),expected,'D4 reopen B');
  }
  function stored(){
    const rows=port.read('A');
    assert.equal(rows.length,1,'A count');
    assert.ok(rows[0].receipt && rows[0].receipt!=='R0');
    assert.deepEqual(rows,[{key:'K',child:'A',club:'Art',state:'pending',receipt:rows[0].receipt}]);
    return rows[0].receipt;
  }
  function verify(){
    otherChild();
    const receipt=stored();
    assert.equal(app.status().result,'received','receipt is not allocation');
    assert.equal(app.status().receipt,receipt);
    assert.deepEqual(app.reopen('A'),[{child:'A',club:'Art',state:'pending',receipt}]);
  }
  otherChild();
  assert.deepEqual(port.read('A'),[]);
  return {port,draft,app,stored,verify,otherChild};
}

for (const [name,extra] of [['omitted',{}],['specified',{note:'weekdays'}]]){
  test('D1+D4 '+name,()=>{
    const t=setup(extra);
    t.app.submit('ok');
    t.verify();
  });
}
test('D2+D4 rejection then retry',()=>{
  const t=setup({note:'weekdays'});
  t.app.submit('reject');
  t.otherChild();
  assert.equal(t.app.status().result,'rejected');
  assert.deepEqual(t.app.status().draft,t.draft,'retain draft');
  assert.deepEqual(t.port.read('A'),[]);
  assert.deepEqual(t.app.reopen('A'),[]);
  t.app.submit('ok');
  t.verify();
  assert.deepEqual(t.port.events,['post K','post K']);
});
test('D3+D4 lost reply then reconcile',()=>{
  const t=setup();
  t.app.submit('lost');
  assert.equal(t.app.status().result,'unknown');
  t.otherChild();
  const original=t.stored();
  t.app.reconcile();
  assert.deepEqual(t.port.events,['post K','lookup K'],'lookup before retry');
  t.verify();
  assert.equal(t.app.status().receipt,original);
});