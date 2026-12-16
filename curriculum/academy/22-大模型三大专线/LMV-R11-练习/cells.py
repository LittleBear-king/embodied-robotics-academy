import sys

def solve(n,m,records,mode):
    if not (1<=n<=16 and 1<=m<=16):
        return 'invalid_record'
    ids=set()
    for i,text,r,c,h,w in records:
        if i in ids or not (0<=r<n and 0<=c<m and 0<h<=n-r and 0<w<=m-c):
            return 'invalid_record'
        ids.add(i)
    grid = [[None]*m for _ in range(n)]
    for i,text,r,c,h,w in records:
        for row in range(r,r+h):
            for col in range(c,c+w):
                if grid[row][col] is not None:
                    return 'invalid_grid'
                grid[row][col] = i,text
    if any(cell is None for row in grid for cell in row):
        return 'invalid_grid'
    if mode=='input_order':
        return ','.join(x[0] for x in records)
    out,seen=[],set()
    for row in grid:
        for i,text in row:
            key=text if mode=='dedup_text' else i
            if mode=='repeat' or key not in seen:
                out.append(i)
                seen.add(key)
    return ','.join(out)

def main(mode):
    for line_no,l in enumerate(open('cells.txt',encoding='ascii')):
        if l.startswith('#'):
            continue
        dims,raw,want = map(str.strip,l.split('|'))
        n,m=map(int,dims.split())
        records=[]
        for row in raw.split(','):
            i,t,*v=row.split(':')
            records.append((i,t,*map(int,v)))
        got=solve(n,m,records,mode)
        if got!=want:
            raise ValueError(f'vector {line_no}')
        print(line_no,got)

if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'good')
