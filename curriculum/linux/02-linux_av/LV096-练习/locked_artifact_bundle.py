"""LV096 finite toy bytes. No packages are installed, fetched, parsed, or executed."""
import copy
import hashlib
import itertools
import json
import sys

PROFILES = {"x64":("x86_64","layout-x"),"arm64":("aarch64","layout-a")}
INPUT = b"2,3,5,7\n"
RECIPE = b"streamforge course recipe 1\n"
OUTPUTS = ("input-fixture.txt","model-report.json")
NEGATIVES = """unknown_profile invalid_release wrong_env_arch wrong_env_abi
wrong_env_locale wrong_env_epoch duplicate_lock missing_transitive extra_locked wrong_lock_version
wrong_lock_target wrong_lock_role wrong_lock_filename malformed_digest blob_unavailable blob_size
blob_hash wrong_manifest_release wrong_manifest_profile wrong_manifest_lock duplicate_output
missing_output output_size output_hash wrong_material_key""".split()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def context(profile="x64",release="r1"):
    return {"profile":profile,"release":release,"arch":PROFILES[profile][0],
            "abi":"sf-abi3","locale":"C","source_stamp":17,
            "os":"linux-model","interpreter":"python-symbolic-3"}


def check_context(c):
    require(c["profile"] in PROFILES,"unknown_profile")
    require(c["release"] in ("r1","r2"),"invalid_release")
    require(c["arch"]==PROFILES[c["profile"]][0],"wrong_env_arch")
    require((c["abi"],c["os"],c["interpreter"])==("sf-abi3","linux-model","python-symbolic-3"),
            "wrong_env_abi")
    require(c["locale"]=="C","wrong_env_locale")
    require(type(c["source_stamp"]) is int and c["source_stamp"]==17,"wrong_env_epoch")


def graph(c):
    p=c["profile"]
    layout=PROFILES[p][1]
    rev="3.1" if c["release"]=="r2" else "3.0"
    return {"frontend":("1.4","all",("clockmap","framer",layout)),
            "framer":("2.0","all",("samplecore",)),
            "clockmap":("1.1","all",("samplecore",)),
            "samplecore":(rev,p,()),
            layout:("1.0",p,()),
            "packager":("1.0","all",("template",)),
            "template":("4.0","all",())}


def all_roles(nodes):
    resolved={}
    for role,root in (("runtime","frontend"),("build","packager")):
        todo=[root]
        while todo:
            q=todo.pop()
            if q not in resolved:
                resolved[q]=role
                todo.extend(nodes[q][2])
            else:
                require(resolved[q]==role,"cross-domain fixture")
    return resolved


def payloads(profile,release):
    tag="x64" if profile=="x64" else "arm"
    tail="next" if release=="r2" else "pack"
    layout=PROFILES[profile][1]
    return {"frontend":b"front=fixture-1\n","clockmap":b"clock=1/90000\n",
            "framer":b"framer=7+5+12\n","samplecore":f"core:{tag}:{tail}\n".encode(),
            layout:f"route={layout}\n".encode(),"packager":b"packager=rule1\n","template":b"template=json-v4\n"}


def blob_name(name,version,target):
    return f"{name}-{version}-{target}.blob"


def fixture(c):
    nodes=graph(c)
    roles=all_roles(nodes)
    content=payloads(c["profile"],c["release"])
    rows,store=[],{}
    for name,role in roles.items():
        version,target,_=nodes[name]
        raw=content[name]
        key=blob_name(name,version,target)
        store[key]=raw
        rows.append({"name":name,"role":role,"version":version,"target":target,
                     "filename":key,"bytes":len(raw),"sha256":digest(raw)})
    return rows,store


def canonical_lock(c,rows,store):
    check_context(c)
    nodes=graph(c)
    expected=all_roles(nodes)
    names=[r["name"] for r in rows]
    require(len(names)==len(set(names)),"duplicate_lock")
    require(set(names)<=set(expected),"extra_locked")
    require(set(names)==set(expected),"missing_transitive")
    for r in rows:
        name=r["name"]
        version,target,_=nodes[name]
        require(r["version"]==version,"wrong_lock_version")
        require(r["target"]==target,"wrong_lock_target")
        require(r["role"]==expected[name],"wrong_lock_role")
        key=blob_name(name,version,target)
        require(r["filename"]==key,"wrong_lock_filename")
        d=r["sha256"]
        require(type(d) is str and len(d)==64 and all(ch in "0123456789abcdef" for ch in d),"malformed_digest")
        require(key in store,"blob_unavailable")
        data=store[key]
        require(type(data) is bytes and len(data)==r["bytes"],"blob_size")
        require(digest(data)==d,"blob_hash")
    return {"schema":1,"environment":c,"recipe_sha256":digest(RECIPE),
            "edges":sorted((name,need) for name,rule in nodes.items() for need in rule[2]),
            "rows":sorted(rows,key=lambda item:item["name"])}


def build(c,locked,stamp=None):
    value=sum(int(i) for i in INPUT.decode().strip().split(","))
    report={"schema":1,"profile":c["profile"],"lock":locked,"fixture":"synthetic-av-v1",
            "sum":value,"build_stamp":c["source_stamp"] if stamp is None else stamp}
    return {"input-fixture.txt":INPUT,"model-report.json":canonical(report)+b"\n"}


def manifest(c,lock,out):
    items=[{"name":n,"size":len(out[n]),"sha256":digest(out[n])} for n in sorted(out)]
    return {"release":c["release"],"profile":c["profile"],"lock_sha256":lock,
            "fixture_sha256":digest(INPUT),"outputs":items}


def verify_output(c,key,m,out):
    require(m["release"]==c["release"],"wrong_manifest_release")
    require(m["profile"]==c["profile"],"wrong_manifest_profile")
    require(m["lock_sha256"]==key,"wrong_manifest_lock")
    require(m["fixture_sha256"]==digest(INPUT),"wrong_material_key")
    names=[r["name"] for r in m["outputs"]]
    require(len(names)==len(set(names)),"duplicate_output")
    require(set(names)==set(OUTPUTS) and set(out)==set(OUTPUTS),"missing_output")
    for r in m["outputs"]:
        raw=out[r["name"]]
        require(type(raw) is bytes and len(raw)==r["size"],"output_size")
        require(digest(raw)==r["sha256"],"output_hash")


def bundle(profile="x64",release="r1",permuted=False):
    c=context(profile,release)
    rows,store=fixture(c)
    if permuted:
        rows.reverse()
        store=dict(reversed(list(store.items())))
    lock=canonical_lock(c,rows,store)
    key=digest(canonical(lock))
    out=build(c,key)
    m=manifest(c,key,out)
    verify_output(c,key,m,out)
    return {"lock":lock,"lock_sha256":key,"manifest":m,"output":{n:b.decode() for n,b in out.items()}}


def grids():
    ns,no,nb=0,0,0
    c=context()
    rows,store=fixture(c)
    for bits in itertools.product((False,True),repeat=len(rows)):
        sample=[x for x,on in zip(rows,bits) if on]
        try:
            canonical_lock(c,sample,store)
        except ValueError as exc:
            require(not all(bits) and str(exc)=="missing_transitive","subset grid")
        else:
            require(all(bits),"subset grid")
        ns+=1
    for p in PROFILES:
        c=context(p)
        rows,store=fixture(c)
        expected=canonical(canonical_lock(c,rows,store))
        for order in itertools.permutations(rows[:4]):
            require(canonical(canonical_lock(c,[*order,*rows[4:]],store))==expected,"order grid")
            no+=1
        for row,i in itertools.product(rows[:3],range(5)):
            altered=dict(store)
            key=row["filename"]
            data=altered[key]
            substitute=b"A" if data[i:i+1]!=b"A" else b"B"
            altered[key]=data[:i]+substitute+data[i+1:]
            try:
                canonical_lock(c,rows,altered)
            except ValueError as exc:
                require(str(exc)=="blob_hash","edit grid")
            else:
                raise ValueError("edit grid")
            nb+=1
    return {"subsets":ns,"orderings":no,"equal_length_edits":nb}


def evidence():
    old=bundle()
    arm=bundle("arm64")
    new=bundle("x64","r2")
    c=context()
    key=old["lock_sha256"]
    deterministic=build(c,key)
    drift=build(c,key,stamp=18)
    # A newly authored self-consistent manifest does not make changed bytes equal a rebuild.
    verify_output(c,key,manifest(c,key,drift),drift)
    return {"schema":"lv096.closed.v1","bundles":{"x64":old,"arm64":arm,"upgrade":new},
            "contrasts":{"permuted":bundle(permuted=True)["lock_sha256"],
                         "old_frozen_again":bundle()["lock_sha256"],
                         "old_new_lock_equal":old["lock_sha256"]==new["lock_sha256"],
                         "platform_lock_equal":old["lock_sha256"]==arm["lock_sha256"],
                         "metadata_only_changes_bytes":deterministic!=drift},
            "grids":grids()}


def reject(name):
    c=context()
    rows,store=fixture(c)
    core=next(r for r in rows if r["name"]=="samplecore")
    key=core["filename"]
    lock=digest(canonical(canonical_lock(c,rows,store)))
    out=build(c,lock)
    m=manifest(c,lock,out)
    invariant_context={"unknown_profile":("profile","other"),"invalid_release":("release","latest"),
                       "wrong_env_arch":("arch","aarch64"),"wrong_env_abi":("abi","sf-abi4"),
                       "wrong_env_locale":("locale","other"),"wrong_env_epoch":("source_stamp",18)}
    row_edits={"wrong_lock_version":("version","3.1"),"wrong_lock_target":("target","arm64"),
               "wrong_lock_role":("role","build"),"wrong_lock_filename":("filename","other.blob"),
               "malformed_digest":("sha256","not-a-digest")}
    manifest_edits={"wrong_manifest_release":("release","r2"),
                    "wrong_manifest_profile":("profile","arm64"),
                    "wrong_manifest_lock":("lock_sha256","0"*64),
                    "wrong_material_key":("fixture_sha256","0"*64)}
    try:
        if name in invariant_context:
            k,v=invariant_context[name]
            c[k]=v
            canonical_lock(c,rows,store)
        elif name in row_edits:
            k,v=row_edits[name]
            core[k]=v
            canonical_lock(c,rows,store)
        elif name in manifest_edits:
            k,v=manifest_edits[name]
            m[k]=v
            verify_output(c,lock,m,out)
        elif name in ("duplicate_lock","missing_transitive","extra_locked","blob_unavailable","blob_size","blob_hash"):
            if name=="duplicate_lock":
                rows.append(core.copy())
            elif name=="missing_transitive":
                rows.remove(core)
            elif name=="extra_locked":
                rows.append(core|{"name":"unused"})
            elif name=="blob_unavailable":
                store.pop(key)
            elif name=="blob_size":
                store[key]+=b"X"
            else:
                store[key]=b"core:x64:pAok\n"
            canonical_lock(c,rows,store)
        else:
            if name=="duplicate_output":
                m["outputs"].append(copy.copy(m["outputs"][0]))
            elif name=="missing_output":
                out.pop("model-report.json")
            elif name=="output_size":
                out["model-report.json"]+=b" "
            elif name=="output_hash":
                out=build(c,lock,stamp=18)
            verify_output(c,lock,m,out)
    except ValueError as exc:
        if str(exc)==name:
            print("REJECT "+name)
            return 231+NEGATIVES.index(name)
        raise
    raise RuntimeError("negative accepted "+name)


if __name__=="__main__":
    args=sys.argv[1:]
    if args==["--evidence"]:
        print(json.dumps(evidence(),sort_keys=True,separators=(",",":")))
    elif len(args)==2 and args[0]=="--reject" and args[1] in NEGATIVES:
        raise SystemExit(reject(args[1]))
    else:
        raise SystemExit("usage: --evidence | --reject NAME")
