import os, sys, struct, tempfile, random, math
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'rv32sim'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asm as rv_asm, offline_tool as ot, fuzz_stage2 as fz
from bench import f32

s2 = open(os.path.join(ROOT, 'out', 'conv2d.s'), encoding='utf-8').read()
r6 = open(os.path.join(ROOT, 'bak_r6', 'out', 'conv2d.s'), encoding='utf-8').read()

def valid(b,h,w,ci,co,k):
    nf, nw, no = b*h*w*ci, co*ci*k*k, b*co*h*w
    return 192 <= nf <= 2048 and 72 <= nw <= 400 and 128 <= no <= 2048

rng = random.Random(7)
shapes = set()
# exhaustive-ish K=5 grid
for b in (1,2,4):
    for h in (2,3,4,5,6,7,8,10,12,16,24,32):
        for w in (2,3,4,5,6,7,8,10,12,16,24,32):
            for ci in range(1,17):
                for co in range(1,17):
                    if valid(b,h,w,ci,co,5): shapes.add((b,h,w,ci,co,5))
# K=3 narrow W<=7 or H<=7
for b in (1,2,4):
    for h in range(1,33):
        for w in range(1,33):
            if min(h,w) > 7: continue
            for ci in range(1,23):
                for co in range(1,23):
                    if valid(b,h,w,ci,co,3): shapes.add((b,h,w,ci,co,3))
shapes = sorted(shapes)
rng.shuffle(shapes)
k5 = [s for s in shapes if s[5]==5][:160]
k3 = [s for s in shapes if s[5]==3][:160]
sel = k5 + k3

with tempfile.TemporaryDirectory() as td:
    pk = {}
    for tag, src in [('s2', s2), ('r6', r6),
                     ('r6_dir', ot._patch_conv2d_engine(r6, 'conv2d_nchw_direct')),
                     ('r6_w1d', ot._patch_conv2d_engine(r6, 'conv2d_wino1d'))]:
        sp = os.path.join(td, tag+'.s'); pp = os.path.join(td, tag+'.bin')
        open(sp,'w',encoding='utf-8',newline='\n').write(src)
        rv_asm.write_bin_pkg(rv_asm.assemble_file(sp), pp); pk[tag]=pp
    cases = []
    for (b,h,w,ci,co,k) in sel:
        nf, nw = b*h*w*ci, co*ci*k*k
        feat=[f32(rng.uniform(-1,1)) for _ in range(nf)]; wt=[f32(rng.uniform(-1,1)) for _ in range(nw)]
        cases.append(fz.make_conv2d_case(f'{b}x{h}x{w}_c{ci}->{co}_k{k}', b,h,w,ci,co,k,feat,wt))
    res = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs=[]
        for i,c in enumerate(cases):
            for tag in pk:
                if tag=='r6_w1d' and c[1][2] < 7: continue
                futs.append((i,tag,ex.submit(fz.run_sim_pkg, pk[tag], c[2],c[3],c[4],c[5],c[6],'conv2d',td,f'{i}_{tag}')))
        for i,tag,f in futs:
            ok,st,msg,_=f.result(); res.setdefault(i,{})[tag]=(ok, st[3] if st else None)
    fails = [(cases[i][0],t) for i in res for t,v in res[i].items() if not v[0]]
    print('FAILS:', fails[:20], 'count', len(fails))
    for K in (5,3):
        idx=[i for i,c in enumerate(cases) if c[1][5]==K]
        gs2=math.exp(sum(math.log(res[i]['s2'][1]) for i in idx)/len(idx))
        gr6=math.exp(sum(math.log(res[i]['r6'][1]) for i in idx)/len(idx))
        lose=[(100*(res[i]['s2'][1]-res[i]['r6'][1])/res[i]['s2'][1], cases[i][1], res[i]['s2'][1], res[i]['r6'][1],
               res[i].get('r6_dir',(0,0))[1], res[i].get('r6_w1d',(0,None))[1]) for i in idx if res[i]['r6'][1] < res[i]['s2'][1]]
        lose.sort(reverse=True)
        print(f'\n=== K={K}: n={len(idx)} geomean S2={gs2:.1f} R6={gr6:.1f}  R6 wins {len(lose)} ===')
        for g,d,a,b_,rd,rw in lose[:25]:
            print(f'  {str(d):28s} S2={a:7d} R6={b_:7d} (R6 -{g:.1f}%) r6_dir={rd} r6_w1d={rw}')
