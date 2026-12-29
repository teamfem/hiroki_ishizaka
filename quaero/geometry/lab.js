(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const all = q => Array.from(document.querySelectorAll(q));
  const {run,gradient,interpolant,fraction} = GeometryLab;
  const presets=all('[data-demo]'), tabs=all('[data-method]');
  let mode='cr';
  const palette=[[245,251,249],[157,218,199],[21,132,126],[21,59,97]];
  const signLabel=s=>s>0?'右下がり':s<0?'右上がり':'同点';
  // Physical coordinates increase upwards. Each triangle is anchored at
  // the corner containing the right angle. Draw both maps on one scale.
  function sample(n,m,t,up,size) {
    const cells=[], h=1/n,k=1/m;
    for(let j=0;j<m;j++) for(let i=0;i<n;i++) {
      const x=i*h, y=j*k;
      cells.push(up
        ? [interpolant(x+h,y,-h,k,t,mode),interpolant(x,y+k,h,-k,t,mode)]
        : [interpolant(x,y,h,k,t,mode),interpolant(x+h,y+k,-h,-k,t,mode)]);
    }
    const pixels=new Float64Array(size*size);
    let max=0;
    for(let row=0;row<size;row++){
      const y=1-(row+.5)/size, j=Math.floor(m*y), v=m*y-j;
      for(let col=0;col<size;col++) {
        const x=(col+.5)/size,i=Math.floor(n*x),u=n*x-i;
        const a=cells[j*n+i][(up ? v>u : u+v>1)?1:0], b=gradient(x,y,t);
        const val=Math.sqrt((a[0]-b[0])**2+(a[1]-b[1])**2);
        pixels[row*size+col]=val;
        max=Math.max(max,val);
      }
    }
    return {pixels,max};
  }
  function paint(canvas,up,pixels,peak,n,m) {
    const W=canvas.width, ctx=canvas.getContext('2d'), im=ctx.createImageData(W,W);
    for(let p=0;p<pixels.length;p++){
      const q=3*pixels[p]/peak, i=Math.min(2,Math.floor(q)), w=q-i;
      for(let c=0;c<3;c++)im.data[4*p+c]=(1-w)*palette[i][c]+w*palette[i+1][c];
      im.data[4*p+3]=255;
    }
    ctx.putImageData(im,0,0);
    ctx.beginPath();
    for(let i=0;i<=n;i++){ctx.moveTo(W*i/n,0);ctx.lineTo(W*i/n,W)}
    for(let j=0;j<=m;j++){ctx.moveTo(0,W*j/m);ctx.lineTo(W,W*j/m)}
    for(let i=0;i<n;i++)for(let j=0;j<m;j++){
      ctx.moveTo(W*i/n,W*(j+(up?1:0))/m);
      ctx.lineTo(W*(i+1)/n,W*(j+(up?0:1))/m);
    }
    ctx.lineWidth=m>20?.75:1.6;
    ctx.strokeStyle=m>20?'rgba(16,42,72,.53)':'rgba(12,34,63,.85)';ctx.stroke();
  }
  const rowData=(id,vals,den)=>{
    const row=$(id+'Row'),td=row.querySelectorAll('td');
    row.classList.toggle('active',id===mode);
    const err=v=>Math.sqrt(Number(v)/Number(den)).toFixed(4);
    td[0].textContent=err(vals.plus);td[1].textContent=err(vals.minus);
    td[0].classList.toggle('best',vals.sign<0);
    td[1].classList.toggle('best',vals.sign>0);
    td[2].textContent=vals.delta.replace('-','−');
    td[3].textContent=signLabel(vals.sign);
  };
  function render(){
    const n=+$('n').value, r=$('r').value==='N'?n:+$('r').value, m=n*r, t=+$('t').value;
    const {p,cr,den,q}=run(n,r,t),threshold=5*n*n;
    const unit=a=>a===1?'1':'1/'+a;
    $('grid').textContent='横 '+n+' × 縦 '+m+'　計 '+2*n*m+' 三角形';
    $('qt').textContent=q;
    $('param').textContent='λ = '+t;
    $('edge').textContent='この分割での逆転条件は λ > '+threshold+' です．'+(threshold>=80?'スライダーの範囲では逆転しません．':'');
    $('t').setAttribute('aria-valuetext','λ = '+t);
    const d=94/r,y=48-d/2;
    $('cell').innerHTML='<g transform="translate(8 '+y+')" stroke="#173f59" stroke-width="1.6"><rect width="94" height="'+d+'" fill="#daf0ec"/><path d="M0 '+d+' L94 0 H0Z" fill="#8acec0"/></g><g text-anchor="middle" fill="#163654" font-size="16" font-family="Georgia,serif"><text x="55" y="'+(y+d+16)+'">h = '+unit(n)+'</text><text x="143" y="53">k = '+unit(m)+'</text></g>';
    $('cell').setAttribute('aria-label','幅 '+unit(n)+'，高さ '+unit(m)+' のセル');
    presets.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.demo===[n,$('r').value,t].join('/'))));
    tabs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.method===mode)));
    const W=$('plus').width;
    const a=sample(n,m,t,true,W), b=sample(n,m,t,false,W),peak=Math.max(a.max,b.max);
    paint($('plus'),true,a.pixels,peak,n,m);
    paint($('minus'),false,b.pixels,peak,n,m);
    $('high').textContent=peak.toPrecision(4);
    $('legend').textContent=(mode==='cr'?'CR':'P1')+'補間の |∇u − ∇Iu|．両図の色は共通で，右端は標本最大値です．';
    rowData('p',p,den); rowData('cr',cr,den);
    const exact=v=>'／ '+fraction(v.plus,den)+'　　＼ '+fraction(v.minus,den);
    $('fractions').innerHTML='P1　'+exact(p)+'<br>CR　'+exact(cr);
    $('verdict').textContent=cr.sign<0?'P1は右下がり，CRは右上がりが有利です．':cr.sign===0?'P1は右下がりが有利です．CRは同じ誤差です．':'P1もCRも右下がりが有利です．';
    $('verdict').parentElement.classList.toggle('alt',cr.sign<0);
    $('why').textContent=t===0?'二次式では二乗差の比は3です．縦横比を変えても，この関係は保たれます．':cr.sign<0?'λ が '+threshold+' を超えています．λ を固定して横の分割数を増やし，逆転が続くかを確かめてください．':cr.sign===0?'λ = 5N² です．対角線上の平均値の差が全体の評価で相殺し，CRの二乗差が零になります．':'λ が '+threshold+' より小さいためです．縦横比 r は誤差の大きさを変えますが，この関数族で逆転の境目を決めるのは N です．';
    $('url').value=location.href.split('#')[0]+'#lab/'+[n,$('r').value,t,mode].join('/');
  }
  function choose(n,r,t,kind) {
    $('n').value=n;$('r').value=r;$('t').value=t;mode=kind;render();
  }
  function restore(){
    const a=location.hash.match(/^#lab\/(1|2|4|8)\/(1|2|4|8|N)\/([0-9]|[1-7][0-9]|80)\/(p|cr)$/);
    if(a) choose(...a.slice(1));
    else if(!location.hash) choose(1,1,10,'cr');
    else render();
  }
  for(const b of presets)b.onclick=()=>choose(...b.dataset.demo.split('/'),mode);
  for(const b of tabs)b.onclick=()=>{mode=b.dataset.method;render()};
  for(const id of ['n','r'])$(id).onchange=render;
  let frame;
  $('t').oninput=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(render)};
  $('share').onclick=()=>{$('url').hidden=false;$('url').focus();$('url').select()};
  window.addEventListener('hashchange',restore);
  restore();
})();
