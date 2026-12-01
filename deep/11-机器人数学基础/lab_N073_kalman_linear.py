from fractions import Fraction as Q


def transpose(m):
    return list(zip(*m))


def mul(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in transpose(b)] for row in a]


def add(a, b):
    return [[x+y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def predict(m, p, dt, accel_var):
    f = [[1, dt], [0, 1]]
    g = [[dt*dt/2], [dt]]
    q = [[accel_var*x for x in row] for row in mul(g, transpose(g))]
    return mul(f, m), add(mul(mul(f, p), transpose(f)), q)


def update_position(m, p, z, r):
    if z is None:
        return m, p, None, None
    e, s = z-m[0][0], p[0][0]+r
    k0, k1 = p[0][0]/s, p[1][0]/s
    a = [[1-k0, 0], [-k1, 1]]
    k = [[k0], [k1]]
    krkt = [[r*x for x in row] for row in mul(k, transpose(k))]
    return add(m, [[k0*e], [k1*e]]), add(mul(mul(a,p),transpose(a)),krkt), e, s


def independent_latent_solution():
    # x0, v0 and a are independent unit-variance quantities.
    # Subtract the velocity's mean from v0; these are coefficient vectors.
    px, pv, obs = (1, 1, Q(1,2), 0), (0, 1, 1, 0), (1, 1, Q(1,2), 1)
    dot = lambda a, b: sum(x*y for x,y in zip(a,b))
    vectors = (px, pv)
    obs_variance = dot(obs, obs)
    cross = [dot(v, obs) for v in vectors]
    return ([[1+c/obs_variance] for c in cross],
            [[dot(a,b)-dot(a,obs)*dot(b,obs)/obs_variance for b in vectors] for a in vectors])


def main():
    m0, p0 = [[0], [1]], [[1,0], [0,1]]
    pred_m, pred_p = predict(m0,p0,Q(1),1)
    assert pred_m == [[1],[1]]
    assert pred_p == [[Q(9,4),Q(3,2)],[Q(3,2),2]]
    print("PASS variable naming and exact constant-velocity prediction")
    m, p, e, s = update_position(pred_m,pred_p,2,1)
    assert (m,p) == independent_latent_solution()
    assert (e,s) == (1,Q(13,4)) and e*e/s == Q(4,13)
    assert m == [[Q(22,13)],[Q(19,13)]]
    print("PASS independent augmented Gaussian projection and innovation")
    assert p == [[Q(9,13),Q(6,13)],[Q(6,13),Q(17,13)]]
    assert p[0][0]*p[1][1] - p[0][1]**2 == Q(9,13)
    print("PASS Joseph covariance is symmetric with positive principal minors")
    assert update_position(pred_m,pred_p,None,1) == (pred_m,pred_p,None,None)
    assert update_position(pred_m,pred_p,0,1)[0] != pred_m
    m_gap,p_gap = predict(pred_m,pred_p,Q(1),1)
    assert m_gap == [[2],[1]] and p_gap[0][0] == Q(15,2)
    print("PASS missing observation preserves prediction, differs from zero, and gap grows covariance")
    z = [[0,0],[0,0]]
    assert predict(m0,z,Q(2),1)[1] == [[4,4],[4,4]]
    assert predict(m0,z,Q(1,2),1)[1] == [[Q(1,64),Q(1,16)],[Q(1,16),Q(1,4)]]
    assert predict(m0,z,Q(0),1) == (m0,z)
    print("PASS held acceleration noise scales with three distinct powers of the measured time step")
    shifted_m = add(pred_m,[[100],[0]])
    shifted = update_position(shifted_m,pred_p,102,1)
    assert shifted == (add(m,[[100],[0]]),p,e,s)
    no_cross = [[Q(9,4),0],[0,2]]
    assert update_position(pred_m,no_cross,2,1)[0][1][0] == 1
    print("PASS coordinate offset invariance and lost cross-covariance negative control")


if __name__ == "__main__":
    main()

