"""Run only after verify.py on the dedicated kind cluster."""
import subprocess as sp,json,time
from pathlib import Path
from datetime import datetime,timezone
out=Path('rehearsal/evidence')
report={}
def call(*args,data=None,fail=None):
    p=sp.run(args,input=data,text=True,capture_output=True,timeout=80)
    if fail:
        if not p.returncode or fail not in p.stderr:raise RuntimeError('unexpected rejection: '+p.stderr[:300])
    elif p.returncode:raise RuntimeError(p.stderr[:400])
    return p.stdout.strip()
def k(*args,**kw):return call('kubectl','-n','dispatch',*args,**kw)
if k('config','current-context')!='kind-rc-sec':raise SystemExit('wrong cluster')
def record(key,value):
    print(key,value,flush=True)
    report[key]=value
def current():return json.loads(k('get','deploy','reader','-o','json'))
def patch(obj,*extra,**kw):
    return k('patch','deployment','reader','-p',json.dumps({'spec':{'template':{'spec':obj}}}),*extra,**kw)
k('apply','-f','controls/admission.yaml')
time.sleep(4)
patch({'containers':[{'name':'api','securityContext':{'privileged':True,'allowPrivilegeEscalation':True}}]},'--dry-run=server',fail='dispatch-privilege-denied')
patch({'serviceAccountName':'observer'},'--dry-run=server',fail='dispatch-identity-denied')
patch({'containers':[{'name':'api','securityContext':{'privileged':False}}]},'--dry-run=server')
record('admission',{'privileged':'denied','identity_swap':'denied','control':'allowed'})
image=(out/'image.txt').read_text().strip()
assert current()['spec']['template']['spec']['containers'][0]['image']==image
start=time.time_ns()
approval=dict(artifact=image,finding='SYNTHETIC-HIGH',start=start,until=start+6000000000,ticket='TEST-401')
case=dict(artifact=image,finding=approval['finding'],severity='HIGH',fix_available=False,approver='risk-owner',
    requester='release',environment='isolated-canary',egress_restricted=True,approval=approval)
def decide(**changes):
    return json.loads(call('opa','eval','-f','raw','-d','controls/exception.rego','--stdin-input','data.emergency.allow',data=json.dumps(case|changes)))
checks={'approved':decide(),'other_image':decide(artifact='other'),'critical':decide(severity='CRITICAL'),
    'patch_available':decide(fix_available=True),'self_approval':decide(requester='risk-owner'),
    'production':decide(environment='production'),'no_compensating_control':decide(egress_restricted=False)}
time.sleep(max(0,(approval['until']-time.time_ns())/1e9)+.1)
checks['expired']=decide()
assert checks['approved'] and sum(checks.values())==1
record('fixture_decisions',checks)
# One stable ClusterIP across both revisions. Read only version numbers.
service=dict(apiVersion='v1',kind='Service',metadata=dict(name='reader'),spec=dict(selector=dict(app='reader'),ports=[dict(port=8080)]))
k('apply','-f','-',data=json.dumps(service))
ip=k('get','svc','reader','-o','jsonpath={.spec.clusterIP}')
def rollout():
    k('rollout','status','deploy/reader','--timeout=60s')
def sample(n,failed=False):
    # Each iteration makes a new connection, with no retry on error.
    script='for i in $(seq 1 '+str(n)+'); do wget -S -T 2 -O /dev/null http://'+ip+':8080/version 2>&1; echo; sleep 0.2; done'
    result=k('exec','allowed','--','sh','-c',script)
    codes=[int(row.split()[1]) for row in result.splitlines() if row.strip().startswith('HTTP/')]
    assert codes==[503 if failed else 200]*n,result[:260]
    report.setdefault('http_batches',[]).append(codes)
    return n
rollout()
time.sleep(2)
record('baseline_200',sample(5))
before=current()
old=before['metadata']['annotations']['deployment.kubernetes.io/revision']
def undo():
    k('rollout','undo','deployment/reader','--to-revision='+old)
    rollout()
t0=time.monotonic()
try:
    patch({'containers':[dict(name='api',env=[dict(name='VAULT_ADDR',value='http://127.0.0.1:1')])]})
    rollout()
    time.sleep(2)
    d=current()
    assert d['status']['readyReplicas']==1 and d['status']['updatedReplicas']==1
    record('ready_during_fault',1)
    record('consecutive_503',sample(3,True))
    t1=time.monotonic()
except BaseException:
    undo()
    raise
undo()
time.sleep(2)
sample(1)
t2=time.monotonic()
record('undo_to_verified_200_s',round(t2-t1,2))
record('change_to_verified_200_s',round(t2-t0,2))
record('recovery_200',1+sample(19))
after=current()
assert after['spec']['template']==before['spec']['template']
record('original_template_restored',True)
report['utc']=datetime.now(timezone.utc).isoformat()
(out/'controls.json').write_text(json.dumps(report,indent=2)+'\n')
