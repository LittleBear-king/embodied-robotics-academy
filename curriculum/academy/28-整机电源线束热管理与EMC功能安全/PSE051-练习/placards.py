"""Toy paper-score coverage; not a risk or safety system."""
from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(cells, rows):
    require(cells and len(set(cells)) == len(cells), "domain")
    require(all(s <= set(cells) for s,_ in rows), "outside")
    require(all(code in ("front","back") for _,code in rows), "label")


def names(cells, rows):
    validate(cells, rows)
    return tuple((cell,frozenset(code for subset,code in rows if cell in subset))
                 for cell in cells)


def masks(cells, rows):
    validate(cells, rows)
    positions={k:i for i,k in enumerate(cells)}
    channels={"front":0,"back":0}
    for subset, code in rows:
        channels[code] |= sum(1<<positions[k] for k in subset)
    return tuple((k,frozenset(code for code,mask in channels.items() if mask&(1<<i)))
                 for i,k in enumerate(cells))


def check():
    cells=("red-sun","red-moon","blue-sun","blue-moon")
    subs=[{k for i,k in enumerate(cells) if bits&(1<<i)} for bits in range(16)]
    shapes=list(product(subs,("front","back")))
    n=0
    for rows in product(shapes,repeat=2):
        require(names(cells,rows)==masks(cells,rows),"mismatch")
        n+=1
    rows=(({cells[0],cells[1]},"front"),({cells[1],cells[2]},"back"))
    require([len(s) for _,s in names(cells,rows)]==[1,2,1,0],"mixed-coverage")
    require(names(cells, rows) == names(cells, rows+rows), "repeated-placards")
    for domain, rows, msg in (((),(),"domain"),(cells,(({"other"},"front"),),"outside"),
                              (cells,((set(),"invalid"),),"label")):
        try:
            masks(domain,rows)
        except ValueError as exc:
            require(str(exc)==msg,"wrong-error")
        else:
            raise RuntimeError("inadmissible paper table")
    print(f"fictional placard pairs: {n}; worked contrasts: 2; negative inputs: 3")


if __name__=="__main__":
    check()
