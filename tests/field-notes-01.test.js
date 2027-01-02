// Run from the repository root with Node.js. No dependencies.
// Exercise the article's actual handlers on a small DOM stub, without testing layout.
const fs=require('node:fs'), assert=require('node:assert/strict'), vm=require('node:vm');
const html=fs.readFileSync('blog/posts/field-notes-01.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const elements=Object.fromEntries([...html.matchAll(/ id="([\w-]+)"/g)].map(m=>[m[1],{
 disabled:true, attrs:{}, dataset:{}, label:{},classList:{toggle(k,v){this[k]=v}},
 addEventListener(evt,fn){this[evt]=fn},focus(){},querySelector(){return this.label},
 setAttribute(k,v){this.attrs[k]=v}
}]));
const el=id=>{assert.ok(elements[id],id);return elements[id]};
const pots=Array.from({length:6},(_,i)=>el('pot-'+(i+1)));
const document={getElementById:el,querySelectorAll:s=>s==='#groups button'?[...pots,el('two'),el('three'),el('spread')]:pots};
vm.runInNewContext(script,{document});
function press(id){assert.equal(el(id).disabled,false,id);el(id).click()}
for(const first of [false,true])for(const side of ['left','right']){
 assert.equal(el('place').textContent,'どちらの鉢？');
 if(first)press('open-note');
 press(side);
 assert.ok(el('left').disabled && el('right').disabled);
 if(!first)press('open-note');
 assert.equal(el('place').textContent,'右の鉢');
 assert.equal(el('sequence').textContent.startsWith('メモ'),first);
 assert.ok(el('verdict').textContent.includes(side==='left'?'比べられません':'3℃上がりました'));
 press('again');
}
for(const q of [2,3]){
 let ok=0;
 for(let i=0;i<q**6;i++){
   press(q===2?'two':'three');
   assert.equal(el('line-C').hidden,q===2);
   const counts=Array(q).fill(0);
   for(let j=0;j<6;j++){
     const expected=Math.floor(i/q**j)%q;
     for(let c=0;c<(expected-Math.floor(j*q/6)+q)%q;c++)press('pot-'+(j+1));
     counts[expected]++;
     assert.equal(pots[j].label.textContent,'ABC'[expected]);
   }
   const pass=counts.every(x=>x<=2);
   assert.equal(el('check').classList.enough,pass);
   for(let j=0;j<q;j++){
      const s='ABC'[j];
      assert.equal(el('line-'+s).textContent,s+'　'+counts[j]+'鉢');
   }
   if(pass)ok++;
 }
 assert.equal(ok,q===2?0:90);
 press('spread');
 assert.equal(el('check').classList.enough,q===3);
 console.log('q',q,'all assignments checked',q**6,'successful',ok);
}
console.log('All four two-pot cases & resets passed');
