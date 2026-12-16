import sys

def map_cue(n,p,d,a,b,mode):
    if not (0<n<=128 and 0<=p<=n and 0<=d<=128 and 0<=a<b<=n):
        return 'invalid'
    if not d:
        return f'{a}:{b}'
    if mode=='shift_all':
        return f'{a+d}:{b+d}'
    if mode=='hold' and a<p<b:
        return f'{a}:{b+d}'
    if mode=='left_start' and a==p:
        return f'{a}:{b+d}'
    out=[]
    if a<p:
        out.append((a,min(b,p)))
    if b>p:
        out.append((max(a,p)+d,b+d))
    return ','.join(f'{left}:{right}' for left,right in out)

def main(mode):
    for i,line in enumerate(open('timeline.txt',encoding='ascii')):
        if line.startswith('#'):
            continue
        *nums,want=line.split()
        got=map_cue(*map(int,nums),mode)
        if got!=want:
            raise ValueError(f'vector {i}')
        print(i,got)

if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'good')
