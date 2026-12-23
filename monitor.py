"""Expose the last completed run as gauges on an isolated Docker bridge."""
from pathlib import Path
import json,subprocess,time,tempfile,urllib.request as http,base64,secrets
def docker(*a):
    return subprocess.check_output(['docker',*a],text=True).strip()
D=Path(tempfile.mkdtemp())
D.chmod(0o755)
metrics=json.loads(Path('evidence/results.json').read_text())|json.loads(Path('evidence/timing.json').read_text())
(D/'metrics').write_text(''.join('release_test_'+key+' '+str(int(value))+'\n' for key,value in metrics.items()))
(D/'prom.yml').write_text('''global:
  scrape_interval: 2s
scrape_configs:
  - job_name: rehearsal
    fallback_scrape_protocol: PrometheusText0.0.4
    static_configs:
      - targets: ['dispatch-metrics:8080']
''')
docker('network','create','dispatch-monitor')
def start(name,*args):
    docker('run','-d','--name','dispatch-'+name,'--network','dispatch-monitor',*args)
start('metrics','-v',str(D)+':/web:ro','busybox:1.37','httpd','-f','-p','8080','-h','/web')
start('prom','-v',str(D/'prom.yml')+':/etc/prometheus/prometheus.yml:ro','prom/prometheus:v3.5.0')
pw=secrets.token_hex(18)
start('grafana','-p','127.0.0.1:3339:3000','-e','GF_SECURITY_ADMIN_PASSWORD='+pw,
 '-e','GF_AUTH_ANONYMOUS_ENABLED=true','-e','GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer','grafana/grafana:12.1.0')
def api(path,data=None):
    req=http.Request('http://127.0.0.1:3339/api/'+path,json.dumps(data).encode() if data else None,
      {'Content-Type':'application/json','Authorization':'Basic '+base64.b64encode(('admin:'+pw).encode()).decode()})
    return json.load(http.urlopen(req,timeout=5))
for i in range(60):
    try:
        if api('health')['database']=='ok':break
    except OSError:time.sleep(1)
api('datasources',dict(name='Release',type='prometheus',uid='release',access='proxy',url='http://dispatch-prom:9090'))
dashboard=dict(title='Release controls | Last completed run',uid='release-test',panels=[
 dict(id=i+1,type='stat',title=label,gridPos=dict(x=i%3*8,y=i//3*6,w=8,h=6),
 datasource=dict(type='prometheus',uid='release'),targets=[dict(expr='release_test_'+key,instant=True,refId='A')])
 for i,(key,label) in enumerate([('v1','Reads before rotation'),('v2','Reads after rotation'),('rotation_errors','Failed reads'),('vault_audit_errors','Vault audit errors'),('rbac_checks','RBAC checks'),('scan_sign_verify_ms','Scan and signature checks (ms)')])])
Path('dashboard.json').write_text(json.dumps(dashboard,indent=2)+'\n')
print(api('dashboards/db',dict(dashboard=dashboard))['url'])
for i in range(20):
    result=api('datasources/proxy/uid/release/api/v1/query?query=release_test_v2')['data']['result']
    if result:break
    time.sleep(1)
assert result and int(result[0]['value'][1])==metrics['v2']
print('Grafana to Prometheus verified')
