"""Offline teaching model, mm. Intervals are supplied bounds, not estimates."""
from math import hypot, isfinite

def measure(obs):
    if obs['unit'] != 'mm' or obs['rev'] != obs['expected_rev']:
        raise ValueError('unit or revision mismatch')
    a, b, c = obs['datum']
    all_points = [a,b,c]+list(obs['points'].values())
    if not all(len(p)==2 and all(isfinite(x) for x in p) for p in all_points):
        raise ValueError('bad point')
    ax,ay = a
    dx,dy = b[0]-ax,b[1]-ay
    scale=hypot(dx,dy)
    if not 59 <= scale <= 61:
        raise ValueError('baseline not credible')
    ex,ey=dx/scale,dy/scale
    def local(p):
        x,y=p[0]-ax,p[1]-ay
        return (x*ex+y*ey,-x*ey+y*ex)
    if local(c)[1] <= 2:
        raise ValueError('handedness witness missing')
    xy={k:local(p) for k,p in obs['points'].items()}
    n,m=4,3
    def pos(i,j): return (10+12*i,8+10*j)
    required={(0,0),(3,0),(0,2),(3,2),(1,1)}
    if not required <= xy.keys():
        raise ValueError('missing witness or corner')
    if any(not (0<=i<n and 0<=j<m) for i,j in xy):
        raise ValueError('invalid index')
    u=obs['radial_bound']; tol=obs['tol']
    if not (isfinite(u) and isfinite(tol) and u>=0 and tol>0):
        raise ValueError('invalid uncertainty')
    residual={k:hypot(p[0]-pos(*k)[0],p[1]-pos(*k)[1]) for k,p in xy.items()}
    state={k:('IN' if e+u<=tol else 'OUT' if e-u>tol else 'REVIEW') for k,e in residual.items()}
    tr=xy[3,2];bl=xy[0,0];br=xy[3,0];tl=xy[0,2]
    closure=hypot(*(tr[k]+bl[k]-br[k]-tl[k] for k in (0,1)))
    verdict='FAIL' if 'OUT' in state.values() else 'REVIEW' if 'REVIEW' in state.values() else 'PASS' if len(xy)==n*m else 'SAMPLED'
    return dict(verdict=verdict,pitch=((br[0]-bl[0])/3,(tl[1]-bl[1])/2),closure=closure,state=state,residual=residual)

def example(bump=0,shift=(0,0)):
    # Rigid transform: a 90-degree rotation followed by a translation.
    def world(x,y):return (37-y+shift[0],-12+x+shift[1])
    return dict(unit='mm',rev='A',expected_rev='A',datum=[world(0,0),world(60,0),world(0,9)],
                points={(i,j):world(10+12*i+(bump if (i,j)==(1,1) else 0),8+10*j) for i in range(4) for j in range(3)},radial_bound=.06,tol=.30)

if __name__=='__main__':
    for d in [0,.26,.50]:
        r=measure(example(d))
        print(f'bump={d:.2f}  pitch={r["pitch"]}  closure={r["closure"]:.4f}  witness={r["residual"][1,1]:.4f}  {r["verdict"]}')
