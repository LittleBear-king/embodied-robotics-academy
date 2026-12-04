from argparse import ArgumentParser
from pathlib import Path
import json
import mujoco

PARTS=((0,.5,2,0),(3,.5,1,0))
PROXY=((1.5,1.5,3,0),)
VIS=(6,.5,1,3)
PRESERVED='<inertial pos="1 0 0" mass="3" diaginertia=".5 6.5 6.5"/>'

def compile_card(geoms, mode='true', groups='0 0', explicit=''):
    body=''.join(f'<geom type="box" pos="{x} 0 0" size="{h} .5 .5" mass="{m}" group="{g}" contype="{int(g==0)}" conaffinity="{int(g==0)}"/>' for x,h,m,g in geoms)
    xml=(f'<mujoco><compiler inertiafromgeom="{mode}" inertiagrouprange="{groups}"/>'
         f'<worldbody><body name="witness"><joint type="hinge" axis="0 0 1"/>{explicit}{body}'
         '</body></worldbody></mujoco>')
    model=mujoco.MjModel.from_xml_string(xml)
    i=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,'witness')
    def tidy(v): return round(float(v),10)+0.0
    return {'mass':tidy(model.body_mass[i]),
            'body_ipos':[tidy(v) for v in model.body_ipos[i]],
            'inertia_principal_sorted':sorted(tidy(v) for v in model.body_inertia[i]),
            'ngeom':int(model.ngeom)}

def intervals(rows):
    return [(x-h,x+h) for x,h,_,g in rows if g==0]

def inside(xs,t):
    return any(a<=t<=b for a,b in xs)

if __name__=='__main__':
    if mujoco.__version__!='3.11.0':
        raise RuntimeError('use the designated offline MuJoCo 3.11.0 interpreter')
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    cards={'two_material_boxes':compile_card(PARTS),
           'proxy_infers_mass':compile_card(PROXY),
           'visual_excluded':compile_card(PARTS+(VIS,)),
           'visual_contaminates':compile_card(PARTS+(VIS,),groups='0 3'),
           'explicit_auto':compile_card(PROXY,'auto',explicit=PRESERVED),
           'forced_inference':compile_card(PROXY,'true',explicit=PRESERVED),
           'explicit_false':compile_card(PROXY,'false',explicit=PRESERVED)}
    grid={}
    for x in (2,3,5):
        for m in (1,2,4):
            grid[f'{x},{m}']=compile_card(((0,.5,2,0),(x,.5,m,0)))
    shape={str(t/2):[inside(intervals(PARTS),t/2),inside(intervals(PROXY),t/2)]
           for t in range(-3,9)}
    report={'scope':'synthetic-compilation-only','engine':mujoco.__version__,'cards':cards,
            'grid':grid,'probe':'analytic x-axis containment; not collision engine','shape':shape}
    (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
