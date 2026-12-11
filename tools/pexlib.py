import struct
ARGS={0:0,1:3,2:3,3:3,4:3,5:3,6:3,7:3,8:3,9:3,10:2,11:2,12:2,13:2,14:2,15:3,16:3,17:3,18:3,19:3,20:1,21:2,22:2,
 23:'cm',24:'cp',25:'cs',26:1,27:3,28:3,29:3,30:2,31:2,32:3,33:3,34:4,35:4}
# 23 CallMethod(name,self,dest,+var) 24 CallParent(name,dest,+var) 25 CallStatic(obj,name,dest,+var)
FIXED_BEFORE_VAR={'cm':3,'cp':2,'cs':3}
NAMES={0:'Nop',1:'IAdd',2:'FAdd',3:'ISub',4:'FSub',5:'IMul',6:'FMul',7:'IDiv',8:'FDiv',9:'IMod',10:'Not',11:'INeg',12:'FNeg',13:'Assign',14:'Cast',15:'CmpEq',16:'CmpLt',17:'CmpLte',18:'CmpGt',19:'CmpGte',20:'Jmp',21:'JmpT',22:'JmpF',23:'CallMethod',24:'CallParent',25:'CallStatic',26:'Return',27:'StrCat',28:'PropGet',29:'PropSet',30:'ArrayCreate',31:'ArrayLength',32:'ArrayGetElement',33:'ArraySetElement',34:'ArrayFind',35:'ArrayRFind'}
class R:
    def __init__(s,b): s.b=b; s.p=0
    def u8(s): v=s.b[s.p]; s.p+=1; return v
    def u16(s): v=struct.unpack_from('>H',s.b,s.p)[0]; s.p+=2; return v
    def u32(s): v=struct.unpack_from('>I',s.b,s.p)[0]; s.p+=4; return v
    def i32(s): v=struct.unpack_from('>i',s.b,s.p)[0]; s.p+=4; return v
    def f32(s): v=struct.unpack_from('>f',s.b,s.p)[0]; s.p+=4; return v
    def u64(s): v=struct.unpack_from('>Q',s.b,s.p)[0]; s.p+=8; return v
    def s16(s):
        n=s.u16(); v=s.b[s.p:s.p+n]; s.p+=n; return v
def rvalue(r):
    t=r.u8(); pos=r.p-1
    if t==0: v=None
    elif t in (1,2): v=r.u16()
    elif t==3: v=r.i32()
    elif t==4: v=r.f32()
    elif t==5: v=r.u8()
    else: raise ValueError('bad value type %d at %d'%(t,pos))
    return [t,v,pos]   # pos = file offset of the type byte
def parse(b):
    r=R(b); P={}
    assert r.u32()==0xFA57C0DE
    r.u8(); r.u8(); r.u16(); r.u64(); r.s16(); r.s16(); r.s16()
    n=r.u16(); P['strings']=[r.s16().decode('latin1') for _ in range(n)]
    if r.u8():
        r.u64(); fc=r.u16()
        for _ in range(fc):
            r.u16(); r.u16(); r.u16(); r.u8(); ic=r.u16()
            for _ in range(ic): r.u16()
    n=r.u16()
    for _ in range(n): r.u16(); r.u8()
    P['funcs']=[]; P['vars']=[]
    n=r.u16()
    for _ in range(n):
        name=r.u16(); size=r.u32(); end=r.p+size-4
        r.u16(); r.u16(); r.u32(); r.u16()
        nv=r.u16()
        for _ in range(nv):
            r.u16(); r.u16(); r.u32(); P['vars'].append(rvalue(r))
        npr=r.u16()
        for _ in range(npr):
            r.u16(); r.u16(); r.u16(); r.u32(); fl=r.u8()
            if fl&1: r.u16()
            if fl&2: r.u16()
            if fl&4: r.u16()
            if fl&1: pass
        ns=r.u16()
        for _ in range(ns):
            r.u16(); nf=r.u16()
            for _ in range(nf):
                fn=r.u16(); P['funcs'].append(parsefunc(r,fn))
        assert r.p==end,(r.p,end)
    return P
def parsefunc(r,name):
    f={'name':name}
    r.u16(); r.u16(); r.u32(); fl=r.u8(); f['flags']=fl
    npar=r.u16()
    for _ in range(npar): r.u16(); r.u16()
    nl=r.u16()
    for _ in range(nl): r.u16(); r.u16()
    ni=r.u16(); ins=[]
    for _ in range(ni):
        op=r.u8(); a=ARGS[op]
        if isinstance(a,str):
            args=[rvalue(r) for _ in range(FIXED_BEFORE_VAR[a])]
            cnt=rvalue(r); args.append(cnt)
            args+= [rvalue(r) for _ in range(cnt[1])]
        else: args=[rvalue(r) for _ in range(a)]
        ins.append((op,args))
    f['ins']=ins
    return f
