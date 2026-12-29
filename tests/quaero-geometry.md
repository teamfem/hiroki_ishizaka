# Diagonal choice for nodal and edge-average interpolation

QUAERO · Geometry experiment · 29 December 2026

[Japanese experiment and proof](https://teamfem.github.io/hiroki_ishizaka/quaero/geometry/)

## Setting

Let a rectangle of sides $h,k$ be split along the rising ($+$) or falling ($-$) diagonal. Both triangulations have $H_T/h_T=2$ and $Q_T=2(h/k+k/h)$. Take $u$ continuously differentiable on the closed rectangle. For the nodal linear interpolant P and the edge-average Crouzeix–Raviart interpolant C, write

$$
E_{m,\pm}^2=\sum_T\int_T |\nabla(u-I_{m,\pm}u)|^2,\qquad
\Delta_m=E_{m,+}^2-E_{m,-}^2.
$$

This compares interpolation errors. It has no boundary constraints or discrete solution operator.

## Cell identity

Denote the sums of the left and right edge means and of the bottom and top edge means by $X,Y$, respectively. Write $d,e$ for the rising and falling diagonal means, $\delta=u_{00}+u_{11}-u_{10}-u_{01}$ and

$$
M=(X-d-e)/h^2+(Y-d-e)/k^2.
$$

Then $\Delta_P/(hk)=2\delta M$ and $\Delta_C/(hk)=4(d-e)M$. To see this, write the two triangle gradients of each interpolant as its cell mean plus or minus a deviation, taking the lower triangle first. For P the mean consists of the averaged opposite-edge slopes, and for C it is the cell mean of the true gradient by edge-mean preservation and integration by parts. Both means are independent of the diagonal. The deviations are

$$
\begin{aligned}
w_+&=(-\delta/(2h),\delta/(2k))^\top,&
w_-&=(-\delta/(2h),-\delta/(2k))^\top,\\
v_+&=((X-2d)/h,(2d-Y)/k)^\top,&
v_-&=((2e-X)/h,(2e-Y)/k)^\top.
\end{aligned}
$$

Since the triangle mean of the true gradient equals the CR gradient, the orientation-dependent parts of the mean squared errors are $|w|^2-2w\cdot v$ and $-|v|^2$, respectively. Subtraction proves the identities.

For polynomials of total degree at most three the common midpoint cancels in Simpson's rule. Hence $d-e=\delta/6$ and $\Delta_P=3\Delta_C$, including ties. More generally, strict disagreement on a cell is equivalent to $M\ne0$ and $\delta(d-e)<0$.

## A quartic family

On the unit square take $N$ columns and $rN$ rows of equal rectangles, $h=1/N$, $k=1/(rN)$, and

$$
g(x)=x(1-x)(1-2x),\qquad u_\lambda=(x+y)^2+\lambda g(x)(2y-1).
$$

Use the same diagonal in every cell for each of the two global interpolants. For a cell with centre $(\xi_i,\eta_j)^\top$, let $G_i$ be the divided difference of $g$ on its horizontal interval. Integration gives

$$
\delta=2hk(1+\lambda G_i),\quad
M=2/3+\lambda(2\xi_i-1)(2\eta_j-1),\quad
d-e=\delta/6-\lambda h^3k/15.
$$

The last term follows from the difference $8\lambda h^3k$ of the quartic coefficients on the two unit-parameter diagonals and the Simpson residual $-1/120$ for the fourth power. Averaging in the vertical direction cancels the second term of $M$. Averaging in the horizontal direction cancels $G_i$ by telescoping. Thus

$$
\Delta_P=8hk/3,\qquad \Delta_C=8hk(5-\lambda h^2)/45.
$$

At $\lambda=10$ and $r=1$ the differences are $(8/3,-8/9)^\top$ for $N=1$ and $(2/3,1/9)^\top$ for $N=2$. The choice reverses between methods precisely when $\lambda>5N^2$ for this family. No claim of novelty is made.

## Reproduction and scope

From the repository root, use Python 3 with SymPy 1.14.0 and Node.js 24.

~~~sh
python3 tests/quaero-geometry.py
~~~

The script independently integrates the polynomial traces, uses the exact gradient projection identity, sums the resulting cell polynomials and compares all 5,184 rational squared errors for 1,296 settings. It checks both cell identities symbolically and the ten monomials of total degree at most three. All checks passed. Integer comparisons determine the displayed winner. Sampled colours and decimal square roots are illustrative.

[QuaeroGeometry.lean](QuaeroGeometry.lean) is a supplementary, **unexecuted** Lean 4 proof script for the algebraic factorisation, Simpson cancellation and a rational evaluation. Run `lake env lean /absolute/path/to/tests/QuaeroGeometry.lean` from a Lean 4 project with mathlib available. No Lean toolchain was present in the release environment. The finite-element argument itself has not been formalised.

## References

- H. Ishizaka, K. Kobayashi and T. Tsuchiya, [Anisotropic interpolation error estimates using a new geometric parameter](https://doi.org/10.1007/s13160-022-00535-w), 2023.
- H. Ishizaka, [Nitsche’s method under a semi-regular mesh condition](https://doi.org/10.1007/s11075-025-02131-8), §3.5, 2026.
- [Geometry series, part 6](https://teamfem.github.io/hiroki_ishizaka/blog/posts/anisotropic-geometry-06.html).

Prepared with assistance from ChatGPT (OpenAI).
