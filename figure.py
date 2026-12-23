from pathlib import Path
import json
r=json.loads(Path('evidence/results.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1390" viewBox="0 0 1440 1390" font-family="Segoe UI,Arial,sans-serif">']
navy='#0d263c'
green='#00685f'
light='#88efdb'
def rect(x,y,w,h,c,r=18):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
def text(x,y,v,size,c=navy,b=600):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{b}">{v}</text>')
def arrow(x,y):
    s.append(f'<path d="M{x} {y}h66m-14 -12l14 12 -14 12" stroke="{green}" stroke-width="5" fill="none"/>')
rect(0,0,1440,1390,'#eef3f7',0)
rect(0,0,1440,285,navy,0)
text(60,66,'RICARDO CABANILLAS    /    CLOUD SECURITY     +     DEVOPS',27,light)
text(60,157,'The signed image failed review.',78,'white',700)
text(60,231,'4 high findings → patch → 0 high or critical findings',41,'#dceaf5',400)
for y,title,items in [(365,'01    /    RELEASE CHECKS',[('Trivy','Image SBOM','Critical CVE gate'),('Cosign','Signed archive','Local signing key'),('OPA','Pod restrictions','Before apply')]),(710,'02    /    RUNTIME IDENTITY',[('Reader pod','Projected JWT','Audience: vault-local'),('Vault JWT auth','Subject check','6 s client token'),('Vault KV v2','Read one path','Version 1 → 2')])]:
    text(60,y,title,29,green,700)
    for i,(a,b,c) in enumerate(items):
        x=60+469*i
        rect(x,y+38,382,178,'white')
        text(x+25,y+92,a,38)
        text(x+25,y+143,b,30,navy,400)
        text(x+25,y+184,c,29,'#415971',400)
        if i<2:arrow(x+393,y+128)
rect(60,599,1320,61,'#ffe5db')
text(82,641,'RBAC   /   Observer patch denied      •      Release identity denied Secret listing',31,'#913017')
rect(60,944,1320,61,'#ceefe9')
text(82,986,'NetworkPolicy   /   Allowed caller reached the API. Second caller blocked.',32,green)
rect(0,1050,1440,340,navy,0)
text(60,1116,'03    /    PATCHED IMAGE     •     ONE VAULT KV ROTATION',28,light)
for x,k,name in [(60,'v1','Version 1 reads'),(525,'v2','Version 2 reads'),(995,'rotation_errors','Failed reads')]:
    text(x,1220,r[k],82,'white',700)
    text(x,1275,name,34,'white',400)
text(60,1350,'100 HTTP probes   /   Synthetic secret   /   Local Kubernetes',30,light)
Path('diagram.svg').write_text('\n'.join(s+['</svg>']))
