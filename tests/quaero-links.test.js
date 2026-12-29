// Run from the repository root with node tests/quaero-links.test.js.
// Exercise the same inline scripts as the static pages, with no network access.
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const read=p=>fs.readFileSync(p+'index.html','utf8');
const script=path=>read(path).match(/<script>([\s\S]+?)<\/script>/)[1];
const root="https://teamfem.github.io/hiroki_ishizaka/";
const mock=()=>({style:{},setAttribute(name,val){this[name]=val},addEventListener(ev,fn){this[ev]=fn}});
function redirect(old, dest, params) {
 const url=new URL(root+old+params);
 let result;
 vm.runInNewContext(script(old),{location:{search:url.search,hash:url.hash,replace:s=>{result=new URL(s,url)}}});
 assert.equal(result.href,root+dest+params);
 return result;
}
for(const q of ['', '?via=article', '#example', '?q=%23a+b#c3/8/8/0', '#c1/7/0/1', '?d=//example.org#beta']){
 redirect('jarvis/v3/','quaero/v3/',q);
 redirect('jarvis/','quaero/v4/',q);
}
const engine=vm.runInNewContext(script("quaero/v3/").split("CertLab.mount(document")[0]+';CertLab');
let n=0;
for(const mode of Object.keys(engine.cases))for(let i=1;i<=20;i++){engine.run(mode,i);++n}
console.log("v3 scenarios:",n);
let nodes={},win=mock(),location=new URL(root+'quaero/v4/'),doc={getElementById:id=>nodes[id]??=mock()};
const v4=vm.runInNewContext(script('quaero/v4/')+';Lab4',{document:doc,window:win,location});
// Fixed bounds cannot be selected in the baseline case.
let count=0;
for(const m of Object.keys(v4.cases)) for(let i=6;i<=16;i++)for(let k=0;k<=8;k++)for(let f=0;f<=(m==='all'?0:1);f++){
 const state=[m,i,k,f].join('/');
 const params='?ref=paper#'+state;
 let target=redirect('jarvis/','quaero/v4/',params);
 location.href=target.href;win.hashchange();
 assert.equal(nodes.shareField.value,root+'quaero/v4/'+params);
 assert.equal(nodes['opt-'+m]['aria-pressed'],'true');
 assert.equal(nodes.fixed.checked,!!f);
 const lab=v4.run(m,i,k,!!f);
 assert.equal(nodes.rhov.innerHTML,String(lab.rho));
 assert.equal(nodes.thetav.innerHTML,'θ = '+String(lab.theta));
 count++;
}
console.log("Saved v4 states from old URL through display and re-sharing:",count);
nodes={};
// Compare all selectable research note inputs with the full v4 calculation.
const cases=['c1','c3'].map(c=>({...mock(),dataset:{case:c}}));
const trials=Array.from(read('quaero/').matchAll(/href="v4\/" data-trial="(.*?)"/g),m=>Object.assign(new URL(root+'quaero/v4/'),{dataset:{trial:m[1]}}));
assert.equal(trials.length,2);
doc.querySelectorAll=sel=>sel==='[data-case]'?cases:trials;
for(const m of read('quaero/').matchAll(/\sid="([^"]+)"/g))nodes[m[1]]=mock();
nodes.coef.value='8';
vm.runInNewContext(script('quaero/'),{document:doc});
assert.equal(nodes.boundNum.textContent,'19/48');
assert.deepEqual(trials.map(a=>a.hash),['#a83/8/4/0','#c3/8/8/0']);
for(const btn of cases){
 btn.click();for(let k=0;k<=8;k++){
  nodes.coef.value=String(k);nodes.coef.input();
  const mode=btn.dataset.case,res=v4.run(mode,8,k,false);
  assert.equal(nodes.trueNum.textContent,String(res.truth));
  assert.equal(nodes.boundNum.textContent,String(res.E));
  const url=new URL(nodes.deeplink.href,root+'quaero/');
  assert.equal(url.href,root+'quaero/v4/#'+mode+'/8/'+k+'/0');
 }
}
for (const id of ['plan','iso']) {nodes[id].click();assert.equal(nodes.mesh.innerHTML.match(/<polygon/g).length,560)}
console.log("Portal, both views, 18 C1/C3 comparisons, 2 presets passed.");
