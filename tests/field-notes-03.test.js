// Run from the repository root with Node.js 24. No dependencies.
// The same inline script runs in a small DOM stub. This checks its numbers,
// selections and event handlers. Layout and actual browser input are separate.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const html = fs.readFileSync('blog/posts/field-notes-03.html','utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const nodes = {};
for (const [,tag,id,rest] of html.matchAll(/<(\w+) [^>]*?\bid="([^"]+)"([^>]*)>/g)) {
  assert(!nodes[id], 'duplicate ID ' + id);
  nodes[id] = {
    tag, value: Number(rest.match(/\bvalue="(\d+)"/)?.[1] || 0),
    disabled: rest.includes('disabled'), attrs: {}, style: {},
    addEventListener(k,f){ this[k] = f; },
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
const min = (id,v) => assert.equal(txt(id),parseFloat(v.toFixed(2))+'分');
const pct = (id,v) => assert.equal(txt(id),parseFloat((v*100).toFixed(1))+'％');
const dtext = v => v===0?'過不足なし':Math.abs(v)+'分'+(v>0?'不足':'余り');
const bar = (id,v) => assert(Math.abs(parseFloat(el(id).style.width)-10*v)<1e-9);
const initial = () => {
  min('ax',5); min('bx',5); min('first',1); min('second',9);
  min('aOut',6); min('bOut',14); min('ma',3); min('mb',7);
};
initial();
function values(id,lo,hi,step) {
  const input = html.match(new RegExp('<input [^>]*id="'+id+'"[^>]*>'))[0];
  for (const [k,v] of Object.entries({min:lo,max:hi,step}))
    assert(input.includes(k+'="'+v+'"'), input);
  return Array.from({length:(hi-lo)/step+1},(_,i)=>lo+i*step);
}
const xs=values('x',0,6,0.5), slots=values('slot',0,10,0.5);
for(const x of xs) {
  move('x',x);
  const y=10-x;
  min('xOut',x); min('ax',x); min('bx',y); min('al',6-x); min('bl',14-y);
  pct('ar',x/6); pct('br',y/14); min('sum',10); min('maxLoss',5+Math.abs(x-1));
  bar('xBar',x);
}
for(const x of slots) {
  move('slot',x);
  const y=10-x;
  min('slotOut',x); min('first',x); min('second',y); bar('slotBar',x);
  for(const [i,m,n] of [[1,6,14],[2,14,6]]) {
    assert.equal(txt('d'+i+'1'),dtext(m-x)); assert.equal(txt('d'+i+'2'),dtext(n-y));
    min('worst'+i,Math.max(m-x,n-y));
  }
  min('hidden',9+Math.abs(5-x));
  assert(txt('order').includes(x===5?'同じ':x<5?'一枚目':'二枚目'));
}
for(const [k,x] of [['left',1],['middle',5],['right',9],['left',1]]) {
  click(k); min('first',x); assert.equal(el(k).attrs['aria-pressed'],'true');
}
for(const [k,x] of [['zero',0],['rate',3],['loss',1],['equal',5]]) {
  click(k); min('ax',x); assert.equal(el(k).attrs['aria-pressed'],'true');
}
// Independent exact best-response test: compare fractions by cross multiplication.
const av=values('a',6,14,1), bv=values('b',6,14,1), equilibria=[];
const num=(x,y,c)=>Math.min(10*x,c*(x+y));
function canGain(x,y,c,values) {
  return values.filter(z=>num(z,y,c)*(x+y)>num(x,y,c)*(z+y)).length>0;
}
for (const a of av) for (const b of bv) {
  move('a',a); move('b',b);
  min('aOut',a); min('bOut',b); bar('reportBar',10*a/(a+b));
  min('ma',10*a/(a+b)); min('mb',10*b/(a+b));
  min('ua',num(a,b,6)/(a+b)); min('ub',num(b,a,14)/(a+b));
  const A=canGain(a,b,6,av), B=canGain(b,a,14,bv);
  assert.equal(txt('gainA').includes('増えます'),A);
  assert.equal(txt('gainB').includes('増えます'),B);
  assert.equal(txt('status').includes('ナッシュ均衡'),!A&&!B);
  if(!A&&!B) equilibria.push([a,b]);
}
assert.deepEqual(equilibria,[[14,14]]);
click('truth'); initial(); click('upA'); min('ma',5); min('mb',5);
move('b',6); min('ma',7); min('ua',6); click('upB'); min('mb',5);
click('truth'); initial();
console.log('PASS: 13 known allocations, 21 reservations, 81 report pairs, all unilateral deviations and presets. Pure Nash reports:',equilibria);
