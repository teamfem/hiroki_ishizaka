// Run from the repository root with Node.js 24. No dependencies.
// The same inline script runs in a small DOM stub. This checks its numbers,
// selections and event handlers. Layout and actual browser input are separate.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const html = fs.readFileSync('blog/posts/field-notes-02.html','utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const nodes = {};
for (const [,tag,id,rest] of html.matchAll(/<(\w+) [^>]*?\bid="([^"]+)"([^>]*)>/g)) {
  assert(!nodes[id], 'duplicate ID ' + id);
  nodes[id] = {
    tag, value: Number(rest.match(/\bvalue="(\d+)"/)?.[1] || 0),
    disabled: rest.includes('disabled'), checked: false, attrs: {}, style: {},
    b: {}, small: {}, classList: { toggle(k,v){this[k]=v;} },
    addEventListener(k,f){ this[k] = f; },
    querySelector(key){ assert(['b','small'].includes(key)); return this[key]; },
    setAttribute(k,v){ this.attrs[k] = v; }
  };
}
function el(id) { assert(nodes[id],id); return nodes[id]; }
const controls = Object.values(nodes).filter(n=>['input','button'].includes(n.tag));
vm.runInNewContext(script, {document:{getElementById:el,querySelectorAll:()=>controls}});
assert(controls.every(n=>!n.disabled));
const txt=id=>el(id).textContent;
const move=(id,v)=>{el(id).value=v;el(id).input();};
const click=id=>el(id).click();
const time=(id,s)=>assert.equal(txt(id),s+'秒');
let n1=0;
for(let m=1;m<=10;m++) {
  move('used',m);
  for(let a=1;a<=30;a++) {
    move('write',a);
    for(let b=10;b<=60;b+=5) {
      move('find',b);
      const plain=m*b, full=10*a+5*m;
      assert.equal(txt('plainSum'),'合計 '+plain+'秒');
      assert.equal(txt('fullSum'),'合計 '+full+'秒');
      const gain=m*(b-5)-10*a;
      assert(txt('balance').includes(gain===0?'どちらも':gain>0?'十通とも書く方':'書かない方'));
      assert(txt('balance').includes((gain===0?plain:Math.abs(gain))+'秒'));
      const widths=['plainBar','writingBar','readingBar'].map(id=>parseFloat(el(id).style.width));
      assert(Math.abs(Math.max(widths[0],widths[1]+widths[2])-100)<1e-8);
      n1++;
    }
  }
}
click('reset-cost');
assert.equal(txt('plainSum'),txt('fullSum'));
assert.equal(txt('plainSum'),'合計 120秒');

// Independent enumeration: for each choice of prepared envelopes,
// try all requested subsets of cardinality four, without using the formula.
const ids=Array.from({length:10},(_,i)=>i);
const bits=n=>ids.filter(i=>n & (1<<i));
const all=Array.from({length:1024},(_,i)=>i);
const choices=all.map(bits).filter(row=>row.length===4);
assert.equal(choices.length,210);
const env=i=>el('env-'+(i+1));
let n2=0;
for(const plan of all) {
  click('set-0');
  const marked=bits(plan);
  for(const i of marked)env(i).click();
  const r=marked.length;
  const cost=row=>row.reduce((t,i)=>t+(marked.includes(i)?5:30),0);
  let worst=0;
  for(const row of choices){worst=Math.max(worst,cost(row));n2++;}
  const shown=ids.filter(i=>env(i).classList.wanted);
  assert.equal(shown.length,4);
  assert.equal(cost(shown),worst);
  for(const i of ids){
    assert.equal(env(i).attrs['aria-pressed'],String(marked.includes(i)));
    assert.equal(env(i).b.textContent,marked.includes(i)?'記入済':'空欄');
    assert.equal(env(i).small.textContent.trim(),shown.includes(i)?'今朝':'');
  }
  assert.equal(worst,120-25*Math.max(0,r-6));
  time('yday',10*r);time('tday',worst);
  assert(txt('timecheck').startsWith('合計'+(10*r+worst)+'秒．'));
  assert.equal(worst<=60,r>=9);
  assert.equal(10*r+worst===120,r===0||r===10);
  assert(10*r+worst>=120 && 10*r+worst<=180);
  assert.equal(10*r+worst===180,r===6);
  assert(10*r>60||worst>60);
}
for(const [r,t] of [[0,120],[6,120],[8,70],[9,45],[10,20]]){
  click('set-'+r);time('tday',t);time('yday',10*r);
  assert.equal(el('yday').classList.over,r>6);
  assert.equal(el('tday').classList.over,t>60);
}
let n3=0;
for(const changed of [false,true]){
  el('changed').checked=changed;
  el('changed').change();
  for(let d=0;d<=60;d++){
    move('call',d);
    time('callYesterday',30+d);time('callToday',changed?70:45);
    assert.equal(txt('called').includes('一分以内'),!changed&&d<=30);
    assert.equal(txt('called').includes('昨日は'),d>30);
    assert.equal(txt('called').includes('今朝は10秒'),changed);
    const personal=30+d+(changed?70:45);
    time('person',personal);
    for(const include of [false,true]){
      el('include').checked=include;
      el('include').change();
      assert(txt('charge').includes(include?'延べ'+(personal+d)+'秒':'合計'+personal+'秒'));
      n3++;
    }
  }
}
click('reset-call');
time('callYesterday',60);time('callToday',45);
assert.equal(el('changed').checked,false);
assert.equal(el('include').checked,false);
time('person',105);
console.log('PASS. Comparisons:',n1,' / plan-request pairs:',n2,' / telephone cases:',n3);

for(const [mode,earlier,later] of [['later',4,2],['memo',3,2],['before',2,4]]){
  click(mode);
  assert.equal(el(mode).attrs['aria-pressed'],'true');
  assert.equal(txt('earlyCount'),'ご家族と '+earlier+'分');
  assert.equal(txt('lateCount'),'次の患者さんと '+later+'分');
  assert.equal(el('earlyTalk').style.width,earlier*20+'%');
  assert.equal(el('lateTalk').style.width,later*20+'%');
  assert.equal(el('earlyWork').style.width,(5-earlier)*20+'%');
  assert.equal(el('lateWork').style.width,(5-later)*20+'%');
  assert(txt('minuteTotal').endsWith('合わせて'+(earlier+later)+'分です．'));
}
console.log('PASS. All three allocations of ten minutes.');
