// Squared broken H1 seminorms, integrated over the unit square.
// N columns, N*r rows. The numerators use the common denominator 1575*N^6*r^2.
// Only the rendering of the norm and the colour maps uses floating point.
const GeometryLab = (() => {
  'use strict';
  function fraction(a,b) {
    let x=a<0n?-a:a,y=b;
    while(y) [x,y]=[y,x%y];
    return b===x ? String(a/x) : String(a/x)+'/'+String(b/x);
  }
  function run(n,r,t) {
    if(![1,2,4,8].includes(n)||![1,2,4,8].includes(r)||!Number.isInteger(t)||t<0||t>80) throw Error('Invalid parameters');
    const N=BigInt(n), R=BigInt(r), L=BigInt(t), d=N*N, f=d*d, b=R*R;
    const den=1575n*d*f*b;
    const p=1575n*f*(b+1n)+210n*d*L+
      L*L*(240n*b+840n-840n*d*b-1050n*d+735n*f*b+210n*f);
    const c=700n*f*(b+1n)+(70n-140n*b)*d*L+
      L*L*(198n*b+98n-490n*d*b-175n*d+420n*f*b+70n*f);
    function pair(centre,half) {
      const plus=centre+half, minus=centre-half;
      if(plus<=0n || minus<=0n) throw Error('Invalid energy');
      return {plus,minus,delta:fraction(2n*half,den),sign:half>0n?1:half<0n?-1:0};
    }
    return {den,p:pair(p,2100n*R*f),cr:pair(c,140n*R*d*(5n*d-L)),q:fraction(2n*(1n+b),R)};
  }
  const g=x=>x*(1-x)*(1-2*x);
  function gradient(x,y,t) {
    return [2*(x+y)+t*(1-6*x+6*x*x)*(2*y-1),2*(x+y)+2*t*g(x)];
  }
  // Triangle with its two perpendicular legs starting at (x,y).
  // Endpoint values for P1, edge means for CR (Simpson plus the quartic correction).
  function interpolant(x,y,h,k,t,method) {
    const u=(a,b)=>(a+b)**2+t*g(a)*(2*b-1);
    const A=u(x,y), B=u(x+h,y), C=u(x,y+k);
    if(method==='p') return [(B-A)/h,(C-A)/k];
    const X=(A+4*u(x+h/2,y)+B)/6;
    const Y=(A+4*u(x,y+k/2)+C)/6;
    const Z=(B+4*u(x+h/2,y+k/2)+C)/6;
    // Midpoints lie on an affine CR polynomial. The diagonal trace is quartic.
    const diag=Z+t*h**3*k/30;
    return [2*(diag-Y)/h,2*(diag-X)/k];
  }
  return {run,gradient,interpolant,fraction};
})();
if (typeof module !== 'undefined') module.exports=GeometryLab;
