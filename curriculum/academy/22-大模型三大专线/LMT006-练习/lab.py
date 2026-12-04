"""Directed attention audit and integer message-passing witness."""
import json

def matrix(ids, bridge=None):
    return [[j<=i and a==b or bridge==(i,j) for j,b in enumerate(ids)]
            for i,a in enumerate(ids)]

def extra_edges(actual, expected):
    if len(actual)!=len(expected) or any(len(row)!=len(actual) for row in actual+expected):
        raise ValueError("expected square matrices of identical shape")
    return [(i,j) for i,row in enumerate(actual) for j,on in enumerate(row)
            if on and not expected[i][j]]

def dependencies(layers, n):
    """After each layer a query inherits residual and allowed key ancestry."""
    src=[{i} for i in range(n)]
    for m in layers:
        src=[src[i] | set().union(*(src[j] for j,on in enumerate(row) if on))
             for i,row in enumerate(m)]
    return [sorted(s) for s in src]

def readout(layers, signal):
    """Positive, fixed integer accumulation as a structural witness, not softmax."""
    for m in layers:
        signal=[signal[i]+sum(signal[j] for j,on in enumerate(row) if on)
                for i,row in enumerate(m)]
    return signal

if __name__=="__main__":
    good=matrix([0,0,1,1,1]); bad=matrix([0,0,1,1,1],(2,1))
    print(json.dumps(dict(
        faulty_edges=extra_edges(bad,good),
        from_layers=dependencies([bad,good],5),
        isolated=readout([good,good],[0,3,0,0,0]),
        indirect=readout([bad,good],[0,3,0,0,0])),indent=2))
