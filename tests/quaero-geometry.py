"""Run python3 tests/quaero-geometry.py (SymPy and Node.js 18+).

Derive the four energies independently from polynomial traces, not from the
closed forms in model.js. The two coordinates are physical coordinates.
"""
from pathlib import Path
import subprocess
import sympy as S

ROOT = Path(__file__).resolve().parents[1]
x,y,h,k,t,a,b,s = S.symbols('x y h k t a b s')
i,n = S.symbols('i n', integer=True, positive=True)
u = (x+y)**2 + t*x*(1-x)*(1-2*x)*(2*y-1)
true_energy = S.integrate(u.diff(x)**2+u.diff(y)**2,(x,0,1),(y,0,1))

def avg_power(m,step):
    return S.cancel(step**m*(S.summation(i**m,(i,0,n-1))/n).subs(n,1/step))

def grid_mean(expr):
    poly = S.Poly(S.cancel(expr),a,b)
    return S.factor(sum(c*avg_power(v,h)*avg_power(w,k) for (v,w),c in poly.terms()))

def trace(A,B):
    return S.integrate(u.subs({x:A[0]+s*(B[0]-A[0]),y:A[1]+s*(B[1]-A[1])}),(s,0,1))

def triangle(px,py,H,K):
    A,B,C=(px,py),(px+H,py),(px,py+K)
    value=lambda P:u.subs({x:P[0],y:P[1]})
    P=S.Matrix([(value(B)-value(A))/H,(value(C)-value(A))/K]).applyfunc(S.cancel)
    diagonal=trace(B,C)
    CR=S.Matrix([2*(diagonal-trace(A,C))/H,2*(diagonal-trace(A,B))/K]).applyfunc(S.cancel)
    # Integral mean of grad(u) is grad(I_CR u) by the divergence theorem.
    return P.dot(P)-2*P.dot(CR),-CR.dot(CR)

energies={}
for sense,legs in [('plus',[(0,1),(1,0)]),('minus',[(0,0),(1,1)])]:
    triangles=[triangle(a+I*h,b+J*k,(1-2*I)*h,(1-2*J)*k) for I,J in legs]
    for method,parts in zip(('p','cr'),zip(*triangles)):
        energies[method,sense]=S.factor(true_energy+grid_mean(sum(parts)/2))
dp=energies['p','plus']-energies['p','minus']
dc=energies['cr','plus']-energies['cr','minus']
assert S.expand(dp-8*h*k/3)==0
assert S.expand(dc-8*h*k*(5-t*h**2)/45)==0

# Arbitrary rectangle, independent of the chosen polynomial.
H,K,X,Y,D,E,F=S.symbols('H K X Y D E F')
M=(X-D-E)/H**2+(Y-D-E)/K**2
vp=S.Matrix([(X-2*D)/H,(2*D-Y)/K])
vm=S.Matrix([(2*E-X)/H,(2*E-Y)/K])
wp=S.Matrix([-F/(2*H),F/(2*K)])
wm=S.Matrix([-F/(2*H),-F/(2*K)])
assert S.expand(wp.dot(wp)-wm.dot(wm)-2*(wp.dot(vp)-wm.dot(vm))-2*F*M)==0
assert S.expand(vm.dot(vm)-vp.dot(vp)-4*(D-E)*M)==0
for m in range(4):
    for j in range(4-m):
        q=x**m*y**j
        p=lambda X,Y:q.subs({x:X,y:Y})
        diff=S.integrate(p(s,s)-p(s,1-s),(s,0,1))
        assert 6*diff==p(0,0)+p(1,1)-p(0,1)-p(1,0)

js="""
const lab=require('./quaero/geometry/model.js');
for (const n of [1,2,4,8]) for (const r of [1,2,4,8]) for(let t=0;t<=80;t++){
  const v=lab.run(n,r,t);
  console.log([n,r,t,v.den,v.p.plus,v.p.minus,v.cr.plus,v.cr.minus].join(' '));
}
"""
rows=subprocess.check_output(['node','-e',js],cwd=ROOT,text=True).splitlines()
assert len(rows)==1296
for N in [1,2,4,8]:
    for r in [1,2,4,8]:
        formulas=[S.Poly(energies[p,o].subs({h:S.Rational(1,N),k:S.Rational(1,N*r)}),t)
                  for p in ('p','cr') for o in ('plus','minus')]
        for row in rows:
            z,R,L,d,*values=map(int,row.split())
            if (z,R)!=(N,r):continue
            assert [q.eval(L) for q in formulas]==[S.Rational(val,d) for val in values],row
print("Symbolic identities and 10 cubic monomials passed.")
print("1296 states, 5184 squared errors agree exactly with model.js.")
