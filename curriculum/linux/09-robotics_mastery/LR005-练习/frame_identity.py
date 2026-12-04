import argparse
import itertools
import json

OLD=("map","paper","session-u",1)
NEW=("map","paper","session-u",2)
OTHER=("map","paper","session-v",2)


def require(condition,label):
    if not condition:
        raise ValueError(label)


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b))


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))


def translation_bridge(source,target,anchors,same_axes):
    require(source!=target,"same frame")
    require(same_axes is True,"axis evidence missing")
    require(len(anchors)>=2 and len({src for src,_ in anchors})>=2,
            "distinct anchors required")
    offsets={minus(dst,src) for src,dst in anchors}
    require(len(offsets)==1,"contradictory anchors")
    return source,target,offsets.pop()


def convert(identity,point,target,bridges):
    if identity==target:
        return "same",point
    hits=[shift for src,dst,shift in bridges if (src,dst)==(identity,target)]
    require(len(hits)<=1,"ambiguous bridge")
    return ("bridged",plus(point,hits[0])) if hits else ("unknown",None)


def report():
    anchors=(((7,2),(3,3)),((5,5),(1,6)))
    f=translation_bridge(OLD,NEW,anchors,True)
    back=translation_bridge(NEW,OLD,tuple((b,a) for a,b in anchors),True)
    p=(6,0)
    outcome=convert(OLD,p,NEW,[f])
    require(outcome==("bridged",(2,1)),"holdout point")
    require(convert(NEW,outcome[1],OLD,[back])==("bridged",p),"closure")
    require(convert(OLD,p,OLD,[f])==("same",p),"exact identity")
    require(convert(OLD,p,OTHER,[f])==("unknown",None),"same name different session")
    require(convert(OLD,p,NEW,[])==("unknown",None),"same name missing bridge")
    w=(10,-4)
    new_origin=plus(w,(4,-1))
    require(plus(w,p)==plus(new_origin,outcome[1])==(16,-4),"independent world anchor")
    count=0
    for x,y,u,v in itertools.product(range(-2,3),repeat=4):
        bridge=translation_bridge(OLD,NEW,(((0,0),(-u,-v)),((1,1),(1-u,1-v))),True)
        q=convert(OLD,(x,y),NEW,[bridge])[1]
        require(plus((u,v),q)==(x,y) and minus((x,y),q)==(u,v),"independent grid")
        count+=1
    rejects=(
        (lambda: translation_bridge(OLD,NEW,anchors,False),"axis evidence missing"),
        (lambda: translation_bridge(OLD,NEW,anchors[:1],True),"distinct anchors required"),
        (lambda: translation_bridge(OLD,NEW,anchors+(((1,2),(0,0)),),True),"contradictory anchors"),
        (lambda: convert(OLD,p,NEW,[f,f]),"ambiguous bridge"),
    )
    for fn,expected in rejects:
        try:
            fn()
        except ValueError as exc:
            require(str(exc)==expected,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"old":p,"new":outcome[1],"shared_world":plus(w,p),"raw_error":minus(p,outcome[1]),
            "unknown_cases":2,"grid":count,"rejects":len(rejects),"unit":"m","real_motion":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
