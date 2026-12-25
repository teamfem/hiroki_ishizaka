"""One-dimensional heat conduction. Exact checks for the accompanying article.

Python 3.9+, standard library only: python3 heat-sensitivity.py
In a checkout, additionally compare all interactive values with Node.js 18+:
python3 tests/heat-sensitivity.py --check-demo

We differentiate the integrated flux formula and the assembled P1 system.
These checks are independent of the midpoint and nodal formulas of the demo.
Compare them with two localised DWR identities for the same signed errors.
"""
import json
from fractions import Fraction as Q
from pathlib import Path
import subprocess
import sys


def sum_pair(v, w):
    return sum(a*b for a, b in zip(v, w))


def continuum(d):
    # The flux is c-x, c = M1/M0, Mk = integral x^k/a(x) dx.
    # J = M2 - M1^2/M0. Compute (value, derivative) at t=0.
    def moment(k):
        w = [((Q(i+1, 4)**(k+1) - Q(i, 4)**(k+1))/(k+1)) for i in range(4)]
        return sum(w), -sum_pair(w, [*d, 0, 0])
    m0, v0 = moment(0)
    m1, v1 = moment(1)
    m2, v2 = moment(2)
    return m2-m1**2/m0, v2-2*m1*v1/m0+m1**2*v0/m0**2


def solve(A, f):
    # All systems in this check are positive definite.
    rows = [list(r)+[v] for r, v in zip(A, f)]
    for j in range(len(f)):
        pivot = rows[j][j]
        rows[j] = [a/pivot for a in rows[j]]
        for i, row in enumerate(rows):
            if i != j:
                rows[i] = [a-row[j]*b for a, b in zip(row, rows[j])]
    return [row[-1] for row in rows]


def fem(nodes, d):
    # K(t) = K + t B. Subdivide the integrals at jumps, including within cells.
    n = len(nodes)-2
    K = [[Q(0)]*n for _ in range(n)]
    B = [[Q(0)]*n for _ in range(n)]
    f = [Q(0)]*n
    for k, (l, r) in enumerate(zip(nodes, nodes[1:])):
        h = r-l
        db = sum(b*max(Q(0), min(r, Q(i+1, 4))-max(l, Q(i, 4)))
                 for i, b in enumerate(d))
        for i, si in [(k-1, -1), (k, 1)]:
            if 0 <= i < n:
                f[i] += h/2
                for j, sj in [(k-1, -1), (k, 1)]:
                    if 0 <= j < n:
                        K[i][j] += si*sj/h
                        B[i][j] += si*sj*db/h**2
    u = solve(K, f)
    du = solve(K, [-sum_pair(row, u) for row in B])
    z = solve(list(zip(*K)), f)
    adj = -sum_pair(z, [sum_pair(row, u) for row in B])
    assert adj == sum_pair(f, du)
    assert u == [x*(1-x)/2 for x in nodes[1:-1]]
    return sum_pair(f, u), adj


def dwr_cells(nodes, d):
    """Signed cell residuals weighted by the exact dual minus its P1 interpolant.

    Integrate (midpoint-x) times the dual derivative on each cell. For the
    sensitivity, any additive constant in that derivative cancels on the cell.
    The integrands have degree at most two on either side of each jump.
    Simpson integration on each smooth piece is therefore exact. At a jump
    each piece uses its own one-sided coefficient at both of its endpoints.
    """
    means, sensitivities = [], []
    for left, right in zip(nodes, nodes[1:]):
        mid = (left+right)/2
        slope = Q(1, 2)-mid
        mean, sensitivity = Q(0), Q(0)
        for k, b in enumerate([*d, 0, 0]):
            l, r = max(left, Q(k, 4)), min(right, Q(k+1, 4))
            if r <= l:
                continue
            for x, w in [(l, 1), ((l+r)/2, 4), (r, 1)]:
                factor = w*(r-l)*(mid-x)/6
                gradient = Q(1, 2)-x
                mean += factor*gradient
                sensitivity += factor*(-b)*(gradient+slope)
        means.append(mean)
        sensitivities.append(sensitivity)
    return means, sensitivities


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to enable all assertions.')
    meshes = {'two': [0, 2, 4], 'left': [0, 1, 2, 4],
              'right': [0, 2, 3, 4], 'four': [0, 1, 2, 3, 4]}
    directions = [(1, -1), (1, 0), (1, -2)]
    assert continuum((1, 0)) == (Q(1, 12), -Q(7, 192))
    assert continuum((0, 1)) == (Q(1, 12), -Q(1, 192))
    means = [Q(1, 16), Q(9, 128), Q(9, 128), Q(5, 64)]
    results = {}
    for (label, idx), mean in zip(meshes.items(), means):
        nodes = [Q(i, 4) for i in idx]
        ga, gb = (fem(nodes, d)[1] for d in [(1, 0), (0, 1)])
        expected = (-Q(9, 256), -Q(1, 256)) if 1 in idx else (-Q(1, 64), -Q(1, 64))
        assert (ga, gb) == expected
        for d in directions:
            exact, dj = continuum(d)
            jh, dh = fem(nodes, d)
            assert jh == mean and dh == ga*d[0]+gb*d[1]
            dm, ds = dwr_cells(nodes, d)
            assert sum(dm) == exact-jh and sum(ds) == dj-dh
            if label == 'two' and d == (1, -1):
                assert dm == [Q(1, 96), Q(1, 96)]
                assert ds == [-Q(1, 32), Q(0)]
                print('DWR: left, right, total')
                for goal, row in [('mean', dm), ('sensitivity', ds)]:
                    print(goal, *row, sum(row))
            results[label + '/' + str(d[1])] = list(map(str, (exact, jh, dj, dh)))
            print(label, d, 'J, Jh, DJ, DJh =', *results[label + '/' + str(d[1])])
    assert results['two/-2'][2:] == ['-5/192', '1/64']
    for n in (2, 4, 8, 16):
        right = [Q(0)]+[Q(n+i, 2*n) for i in range(n+1)]
        assert fem(right, (1, -1))[1] == 0
    if '--check-demo' in sys.argv:
        src = Path(__file__).resolve().parents[1]/'blog/demos/heat-sensitivity.js'
        js = """
        const { meshes, values } = require(process.argv[1]);
        const results = {};
        for (const key of Object.keys(meshes)) {
          for (const b of [-1, 0, -2]) results[key + '/' + b] = values(key, b);
        }
        process.stdout.write(JSON.stringify(results));
        """
        got = json.loads(subprocess.check_output(['node', '-e', js, str(src)]))
        assert got == results, (got, results)
        print('All 12 interactive cases match the independent exact calculation.')
    print('All checks passed.')


if __name__ == '__main__':
    main()
