"""归一化非线性 RGB 与数字 YCbCr 的教学变换，无设备访问。"""
import csv,math,sys

K={'601':(0.299,0.114),'709':(0.2126,0.0722)}
SAMPLES={'black':(0.,0.,0.),'gray':(.5,.5,.5),'white':(1.,1.,1.),
         'red':(1.,0.,0.),'blue':(0.,0.,1.),'skin-label':(.85,.52,.38)}

def forward(rgb,matrix):
    if len(rgb)!=3 or not all(math.isfinite(v) and 0<=v<=1 for v in rgb): raise ValueError('rgb')
    r,g,b=rgb
    kr,kb=K[matrix]
    y=kr*r+(1-kr-kb)*g+kb*b
    return y,(b-y)/(2*(1-kb)),(r-y)/(2*(1-kr))

def inverse(ycc,matrix):
    y,cb,cr=ycc
    kr,kb=K[matrix]
    r=y+2*(1-kr)*cr
    b=y+2*(1-kb)*cb
    return r,(y-kr*r-kb*b)/(1-kr-kb),b

def encode(ycc,range_label):
    y,cb,cr=ycc
    if range_label=='limited': units=(16+219*y,128+224*cb,128+224*cr)
    elif range_label=='full-demo': units=(255*y,128+255*cb,128+255*cr)
    else: raise ValueError('range')
    return tuple(min(255,max(0,math.floor(v+.5))) for v in units)

def decode(code,range_label):
    y,cb,cr=code
    if range_label=='limited': return (y-16)/219,(cb-128)/224,(cr-128)/224
    if range_label=='full-demo': return y/255,(cb-128)/255,(cr-128)/255
    raise ValueError('range')

def table():
    yield ('sample','matrix','range','R_prime[norm]','G_prime[norm]','B_prime[norm]',
           'Y_prime[norm]','Cb[signed_norm]','Cr[signed_norm]','Y[code]','Cb[code]','Cr[code]')
    for name,rgb in SAMPLES.items():
        for matrix in K:
            for r in ('limited','full-demo'):
                ycc=forward(rgb,matrix)
                yield (name,matrix,r,*rgb,*(f'{v:.9f}' for v in ycc),*encode(ycc,r))
if __name__=='__main__': csv.writer(sys.stdout,lineterminator='\n').writerows(table())
