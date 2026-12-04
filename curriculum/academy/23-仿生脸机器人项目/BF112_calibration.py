"""Offline identifiability exercise. Run: python3 BF112_calibration.py . NumPy required."""
import math
import numpy as np

W,H,F=960,720,800.
def pose(ax,ay):
    a,b=np.deg2rad([ax,ay]); c,s=np.cos,np.sin
    return np.array([[c(b),s(b)*s(a),s(b)*c(a)],[0,c(a),-s(a)],[-s(b),c(b)*s(a),c(b)*c(a)]])
def v(p,q):
    return np.array([p[0]*q[0],p[0]*q[1]+p[1]*q[0],p[1]*q[1],p[2]*q[0]+p[0]*q[2],p[2]*q[1]+p[1]*q[2],p[2]*q[2]])
def evaluate(move,tilt):
    grid=np.zeros((4,6),int); bins=np.zeros(4,int); rows=[]; info=0.
    board=np.array([[(i-4)*.02,(j-2.5)*.02,0] for i in range(9) for j in range(6)])
    for i in range(12):
        z=.65+.04*(i%2)
        sx=[-1,0,1,0][i%4] if move else 0
        sy=[-1,0,1][i//4] if move else 0
        R=pose(([0,18,-24,30][i%4] if tilt else 0), ([-25,8,27][i//4] if tilt else 0))
        T=np.array([sx*.37*z,sy*.27*z,z])
        xyz=board@R.T+T; xy=xyz[:,:2]/xyz[:,2,None]
        uv=F*xy+[W/2,H/2]
        assert ((uv>0)&(uv<[W,H])).all()
        cells=(uv/[W/6,H/4]).astype(int)
        np.add.at(grid,(cells[:,1],cells[:,0]),1)
        theta=math.degrees(math.acos(np.clip(R[2,2],-1.,1.)))
        bins[min(3,int(theta//10))]+=1
        # Already normalized camera coordinates: intrinsic matrix is identity here.
        a,b=R[:,:2].T
        rows.extend([v(a,b),v(a,a)-v(b,b)])
        info+=F*F*np.sum(np.sum(xy*xy,axis=1)**3)
    sv=np.linalg.svd(rows,compute_uv=False)
    rank=int(sum(sv>sv[0]*1e-10))
    return grid,bins,rank,info
if __name__=='__main__':
    for move,tilt in ((False,False),(True,False),(False,True),(True,True)):
        g,b,r,I=evaluate(move,tilt)
        print(f'move={move} tilt={tilt} cells={np.count_nonzero(g)}/24 rank={r} I={I:.1f} angle_bins={b.tolist()}'); print(g)
        assert sum(b)==12 and g.sum()==648 and r==(5 if tilt else 2)
    assert evaluate(True,False)[3]>evaluate(False,False)[3]*100
    # Optional vector figure (no plotting dependencies); only write when explicitly requested.
    import sys
    from pathlib import Path
    if '--svg' in sys.argv:
        svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 810"><rect width="680" height="810" fill="white"/>']
        for n,(move,tilt) in enumerate(((False,False),(True,False),(False,True),(True,True))):
            grid,bins,rank,I=evaluate(move,tilt); y=20+n*200
            svg.append(f'<text x="12" y="{y}" font-family="monospace">move={int(move)}, tilt={int(tilt)}, rank={rank}</text>')
            for row in range(4):
                for col in range(6):
                    val=grid[row,col]; x=10+col*55; y0=y+8+row*40
                    c=round(247-190*(val/180)**.5)
                    svg.append(f'<rect x="{x}" y="{y0}" width="54" height="39" fill="rgb({c},{c},251)"/><text x="{x+10}" y="{y0+23}">{val}</text>')
            for i,count in enumerate(bins):
                x=368+i*76; height=9*count
                svg.append(f'<rect x="{x}" y="{y+140-height}" width="42" height="{height}" fill="#579784"/><text x="{x}" y="{y+138-height}">{count}</text><text x="{x}" y="{y+158}">{["0-10","10-20","20-30","30+"][i]}</text>')
        Path(__file__).with_name('BF112_coverage.svg').write_text('\n'.join(svg+['</svg>']),encoding='utf-8')
