"""LinkedIn and README figure, using the completed local drill."""
import json
from pathlib import Path
from html import escape
d=Path('rehearsal/evidence')
r=json.loads((d/'controls.json').read_text())
v=json.loads((d/'results.json').read_text())
navy='#0B2238'
sea='#006B62'
red='#A7361D'
mint='#87EDDC'
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1620" viewBox="0 0 1440 1620" font-family="Segoe UI,Arial,sans-serif">']
def box(x,y,w,h,c,r=18,b='none'):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" rx="{r}" stroke="{b}" stroke-width="2"/>')
def label(x,y,a,size=32,c=navy,b=600):
    s.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{b}">{escape(str(a))}</text>')
def path(p,c=sea,dash=''):
    s.append(f'<path d="{p}" fill="none" stroke="{c}" stroke-width="5" stroke-dasharray="{dash or "none"}" marker-end="url(#a{c[1:]})"/>')
for c in (sea,red,navy):
    s.append(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0L10 5 0 10Z" fill="{c}"/></marker>')
box(0,0,1440,1620,'#EDF3F7',0)
box(0,0,1440,251,navy,0)
label(58,64,'RICARDO CABANILLAS    /    DEVSECOPS     •     LOCAL KUBERNETES',26,mint)
label(55,153,'A ready pod returning 503s',82,'white',700)
label(59,214,'Release policy, workload identity and automated rollback',38,'#D0E0EC',400)
def lane(y,h,t):
    box(44,y,1352,h,'white',25,'#D2DFE9')
    label(79,y+55,t,29,sea,700)
def node(x,y,w,t,a,style=0):
    bg,fg=[('#EBF1F8',navy),('#D7F5EF',sea),('#FFE8E0',red),(navy,'white')][style]
    box(x,y,w,126,bg)
    label(x+24,y+51,t,35,fg,700)
    label(x+24,y+96,a,27,fg,400)
lane(280,335,'01    /    IMAGE REVIEW     •     TRIVY + COSIGN')
node(79,368,363,'Base image','4 high findings',2)
node(539,368,363,'Rebuild','Update packages')
node(999,368,363,'Candidate','0 high or critical',1)
path('M442 431H531');path('M902 431H991')
label(81,560,'Sign the rebuilt archive and verify it before importing it into the cluster.',32,navy,400)
lane(644,337,'02    /    RELEASE POLICY     •     TWO SEPARATE CHECKS')
node(79,732,601,'OPA exception test','Synthetic finding  /  6 s approval',0)
node(760,732,602,'Kubernetes admission','Server-side policy  /  dispatch namespace',0)
path('M115 858V916',red);path('M795 858V916',red)
label(147,925,'Expired approval denied',32,red)
label(827,925,'Privilege escalation denied',32,red)
lane(1010,381,'03    /    RUNTIME     •     READER DEPLOYMENT')
node(79,1102,363,'HTTP client','ClusterIP service')
node(539,1102,363,'Reader pod','TCP probe passes',3)
node(999,1102,363,'Vault KV','JWT authentication',1)
path('M442 1165H532')
path('M902 1165H992',red,'10 7')
path('M261 1228V1312H712V1236',sea)
label(286,1293,'3 × 503 → undo',30,sea)
label(771,1294,'Fault: wrong Vault address',31,red)
label(771,1340,'Restore previous pod template',30,navy,400)
box(0,1420,1440,200,navy,0)
for x,n,l in [(62,str(r['undo_to_verified_200_s'])+' s','Undo to verified 200'),(580,str(r['recovery_200'])+'/20','Recovery probes'),(1020,str(v['rotation_errors'])+'/100','Rotation errors')]:
    label(x,1517,n,65,mint,700)
    label(x,1574,l,30,'white',400)
Path('controls/recovery.svg').write_text('\n'.join(s+['</svg>']),encoding='utf-8')
