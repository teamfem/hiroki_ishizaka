// The fixed nodes below use units of 1/4. No quadrature or differencing.
// The article derives the chord formula at a=1. The separate Python test
// instead solves the assembled systems, including the derivative equation.
(() => {
  'use strict';
  const meshes = {two: [0,2,4], left: [0,1,2,4], right: [0,2,3,4], four: [0,1,2,3,4]};
  const height = i => i*(4-i); // 32 u(i/4)
  const slope = (i,j) => 4-i-j; // 8 times the slope of a chord

  function fraction(n,d) {
    if (!n) return '0';
    let a=Math.abs(n), b=d;
    while (b) [a,b]=[b,a%b];
    return d===a ? String(n/a) : (n/a)+'/'+(d/a);
  }

  // Direction (1,b). Distances are quarter-integers. All intermediate
  // integers for the displayed fractions are exactly representable.
  function values(key,b) {
    const nodes=meshes[key];
    let area=0, weighted=0;
    for (let k=1; k<nodes.length; ++k) {
      const l=nodes[k-1], r=nodes[k];
      area+=(r-l)*(height(l)+height(r));
      for(let i=l; i<r; ++i) {
        weighted+=slope(l,r)**2 * [1,b,0,0][i];
      }
    }
    return ['1/12',fraction(area,256),fraction(-7-b,192),fraction(-weighted,256)];
  }
  if(typeof module!=='undefined' && module.exports) module.exports={meshes,values};
  if(typeof document==='undefined') return;
  const fig=document.getElementById('heat-demo');
  if(!fig) return;
  const get=id=>fig.querySelector('#'+id);
  const meshButtons=fig.querySelectorAll('[data-mesh]');
  const dirButtons=fig.querySelectorAll('[data-b]');
  let key='two', b=-1;
  const x=i=>48+116*i;
  const y=i=>145-height(i)*24;
  const nodeDots=get('nodes');
  function draw() {
    const idx=meshes[key];
    meshButtons.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.mesh===key)));
    dirButtons.forEach(el=>el.setAttribute('aria-pressed',String(Number(el.dataset.b)===b)));
    get('polygon').setAttribute('points',idx.map(i=>[x(i),y(i)].join(',')).join(' '));
    nodeDots.replaceChildren();
    for(const i of idx) {
      const dot=document.createElementNS('http://www.w3.org/2000/svg','circle');
      dot.setAttribute('cx',x(i));
      dot.setAttribute('cy',y(i));
      dot.setAttribute('r',5);
      nodeDots.appendChild(dot);
    }
    let path='';
    for(let k=1; k<idx.length; ++k) {
      const i=idx[k-1], j=idx[k], q=322-6*slope(i,j)**2;
      path+='M'+x(i)+' '+q+'H'+x(j);
    }
    get('squares').setAttribute('d',path);
    get('weight-b').textContent='B　'+String(b).replace('-','−');
    const out=values(key,b);
    ['average','approx','sense','estimate'].forEach((id,k)=>{
      get(id).textContent=out[k].replace('-','−');
    });
    const split=idx.includes(1);
    const explanation= b===-1
      ? (split ? 'AとBで傾きが異なり，この方向の感度は厳密値と一致します．'
               : 'AとBで傾きが同じです．二つの寄与が打ち消し合います．')
      : b===0
        ? (split ? 'Aだけを変えると，左半分を分割しても感度に誤差が残ります．'
                 : 'Aだけを変えたので，Bとの打ち消し合いは起こりません．')
        : (split ? '左半分を分けると符号は一致しますが，値には差が残ります．'
                 : '厳密解では平均温度が下がり，有限要素解では上がります．');
    get('interpretation').textContent=explanation;
    get('plot-description').textContent='節点は '+idx.map(i=>fraction(i,4)).join('，')+'．'+
      (split ? 'AとBで有限要素解の傾きの二乗は順に9/64，1/64です．' :
               'AとBで有限要素解の傾きの二乗は共に1/16です．');
  }
  meshButtons.forEach(el=>el.addEventListener('click',()=>{key=el.dataset.mesh; draw();}));
  dirButtons.forEach(el=>el.addEventListener('click',()=>{b=Number(el.dataset.b); draw();}));
  draw();
  fig.hidden=false;
})();
