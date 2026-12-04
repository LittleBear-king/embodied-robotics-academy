"""Pure educational relation model. Never invokes Yocto or BitBake."""
import json
from pathlib import Path
FIXTURE=Path(__file__).with_name("cases.json")
VERSIONS={"core":"core-1","robot":"robot-2"}
LAYER_EDGES={"core":(),"robot":("core",)}
RUNTIME={"diag-run":("lib-run",),"lib-run":(),"diag-dev":()}
BUILD={"r-diag":("r-lib","host-generator"),"r-lib":(),"host-generator":()}
PROVIDERS={"diag-run":(("r-diag","robot"),),"diag-dev":(("r-diag","robot"),),
           "lib-run":(("r-lib","core"),)}
RECIPE_LAYER={"r-diag":"robot","r-lib":"core","host-generator":"core"}
MACHINES={"r-diag":{"A"},"r-lib":{"A","B"},"host-generator":{"A","B"}}

def closure(graph,roots):
    todo=list(roots)
    seen=set()
    while todo:
        n=todo.pop()
        if n not in seen:
            todo.extend(graph[n])
            seen.add(n)
    return seen

def inspect(c):
    layers=c["layers"]
    for name,version in layers.items():
        if VERSIONS.get(name)!=version or any(dep not in layers for dep in LAYER_EDGES[name]):
            return dict(status="reject",reason="layer")
    if not set(c["roots"]).issubset(RUNTIME):
        return dict(status="reject",reason="unknown_root")
    packages=closure(RUNTIME,c["roots"])
    recipes=[]
    providers=c.get("providers",PROVIDERS)
    for p in sorted(packages):
        eligible=[r for r,layer in providers.get(p,()) if layer in layers]
        if len(eligible)!=1:
            return dict(status="reject",reason="provider")
        recipes.extend(eligible)
    build=closure(BUILD,recipes)
    if any(RECIPE_LAYER[r] not in layers or c["target"]["machine"] not in MACHINES[r] for r in build):
        return dict(status="reject",reason="machine_or_recipe")
    info=dict(runtime=sorted(packages),build=sorted(build),hardware="not_tested")
    rb=c["readback"]
    if rb is None:
        return info|dict(status="unknown",reason="no_readback")
    if rb["identity"]!=c["target"]:
        return info|dict(status="reject",reason="foreign_artifact")
    if set(rb["packages"])!=packages:
        return info|dict(status="reject",reason="contents")
    return info|dict(status="pass",reason="matched")

def cases():
    b=json.loads(FIXTURE.read_text())
    rb=b["readback"]
    t=b["target"]
    return dict(base=b,missing_layer=b|{"layers":{"robot":"robot-2"}},
        machine=b|{"target":t|{"machine":"B"}},
        foreign=b|{"readback":rb|{"identity":t|{"machine":"B"}}},
        no_readback=b|{"readback":None},
        extra_dev=b|{"readback":rb|{"packages":rb["packages"]+["diag-dev"]}},
        extra_host=b|{"readback":rb|{"packages":rb["packages"]+["host-generator"]}},
        missing_lib=b|{"readback":rb|{"packages":["diag-run"]}},
        dev_root=b|{"roots":["diag-dev"],"readback":rb|{"packages":["diag-dev"]}},
        ambiguous=b|{"providers":PROVIDERS|{"diag-run":[("r-diag","robot"),("r-lib","core")]}})

if __name__=="__main__":
    print(json.dumps({k:inspect(v) for k,v in cases().items()},sort_keys=True))
