"""Single-use, isolated kind cluster only. Do not log credentials."""
import json,subprocess as sp,time,secrets,urllib.request as web,urllib.error as err
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def run(*a,data=None,deny=False):
    p=sp.run(a,input=data,text=True,capture_output=True)
    if deny:
        assert p.returncode and 'forbidden' in p.stderr.lower(),p.stderr[:100]
    elif p.returncode: raise RuntimeError(a[0],p.stderr[:240])
    return p.stdout.strip()
def k(*a,**opts): return run('kubectl','-n','dispatch',*a,**opts)
def apply(d): k('apply','-f','-',data=json.dumps(d))
assert k('config','current-context')=='kind-rc-sec'
assert run('docker','inspect','rc-sec-control-plane','-f','{{.Name}}')=='/rc-sec-control-plane'
report={}
def passed(key,result=True):
    print(key,result,flush=True)
    report[key]=result
k('create','namespace','dispatch')
for sa in ('reader','observer','release'):
    k('create','sa',sa)
k('create','role','rollout','--verb=get,patch','--resource=deployments.apps','--resource-name=reader')
k('create','rolebinding','rollout','--role=rollout','--serviceaccount=dispatch:release')
run('docker','run','-d','--network','kind','--name','dispatch-vault','--cap-add=IPC_LOCK','hashicorp/vault:1.20.2')
ip=run('docker','inspect','dispatch-vault','-f','{{.NetworkSettings.Networks.kind.IPAddress}}')
url='http://'+ip+':8200'
for _ in range(40):
    log=run('docker','logs','dispatch-vault')
    if 'Root Token: ' in log: break
    time.sleep(.5)
root=log.split('Root Token: ')[1].split()[0]
def vault(path,data=None,token=root,blocked=False):
    r=web.Request(url+'/v1/'+path,json.dumps(data).encode() if data!=None else None,{'X-Vault-Token':token})
    try:
        with web.urlopen(r,timeout=5) as f: result=json.loads(f.read() or '{}')
    except err.HTTPError as e:
        if blocked and e.code in [400,403]:return e.code
        raise
    assert not blocked
    return result
vault('sys/audit/file',{'type':'file','options':{'file_path':'/tmp/events'}})
vault('sys/auth/jwt',{'type':'jwt'})
pub=run('docker','exec','rc-sec-control-plane','cat','/etc/kubernetes/pki/sa.pub')
issuer=json.loads(k('get','--raw','/.well-known/openid-configuration'))['issuer']
vault('auth/jwt/config',{'jwt_validation_pubkeys':[pub],'bound_issuer':issuer})
vault('sys/policies/acl/read-one',{'policy':'path "secret/data/demo" { capabilities = ["read"] }'})
vault('auth/jwt/role/reader',dict(role_type='jwt',bound_subject='system:serviceaccount:dispatch:reader',
 bound_audiences=['vault-local'],user_claim='sub',token_policies=['read-one'],token_ttl=6,token_explicit_max_ttl=6,token_no_default_policy=True))
def rotate(): vault('secret/data/demo',{'data':{'key':secrets.token_hex(24)}})
rotate()
def login(sa,aud='vault-local',deny=False):
    jwt=k('create','token',sa,'--audience='+aud)
    return vault('auth/jwt/login',dict(jwt=jwt,role='reader'),token='',blocked=deny)
passed('wrong_subject_http',login('observer',deny=True))
passed('wrong_audience_http',login('reader','elsewhere',True))
t=login('reader')['auth']['client_token']
assert vault('secret/data/demo',token=t)['data']['metadata']['version']==1
passed('other_path_http',vault('secret/data/other',token=t,blocked=True))

time.sleep(7)
passed('expired_http',vault('secret/data/demo',token=t,blocked=True))
def security():
    return dict(runAsNonRoot=True,runAsUser=10001,readOnlyRootFilesystem=True,privileged=False,
                allowPrivilegeEscalation=False,capabilities={'drop':['ALL']})
def pod(sa,c):
    return dict(serviceAccountName=sa,automountServiceAccountToken=False,
      securityContext={'seccompProfile':{'type':'RuntimeDefault'}},containers=[dict(c,securityContext=security())])
image=Path('evidence/image.txt').read_text().strip()
spec=pod('reader',dict(name='api',image=image,imagePullPolicy='Never',
    env=[dict(name='VAULT_ADDR',value=url)],volumeMounts=[dict(name='jwt',mountPath='/identity',readOnly=True)],
    readinessProbe=dict(tcpSocket=dict(port=8080),periodSeconds=2)))
spec['volumes']=[dict(name='jwt',projected=dict(sources=[dict(serviceAccountToken=dict(path='jwt',audience='vault-local',expirationSeconds=600))]))]
labels=dict(app='reader')
deployment=dict(apiVersion='apps/v1',kind='Deployment',metadata=dict(name='reader',namespace='dispatch'),
    spec=dict(replicas=1,selector=dict(matchLabels=labels),template=dict(metadata=dict(labels=labels),spec=spec)))
def policy():
    return json.loads(run('opa','eval','-f','raw','-d','policy.rego','--stdin-input','data.release.allow',data=json.dumps(deployment)))
assert policy()
spec['containers'][0]['securityContext']['privileged']=True
assert not policy()
passed('privileged_rejected')
spec['containers'][0]['securityContext']['privileged']=False
assert policy()
apply(deployment)
for name in ('allowed','blocked'):
    apply(dict(apiVersion='v1',kind='Pod',metadata=dict(name=name,labels={'caller':name}),
        spec=pod('observer',dict(name='client',image='busybox:1.37',imagePullPolicy='Never',command=['sleep','1800']))))
k('rollout','status','deployment/reader','--timeout=70s')
k('wait','--for=condition=Ready','pod/allowed','pod/blocked','--timeout=40s')
identity='--as=system:serviceaccount:dispatch:'
for actor in ['observer','release']:
    k(identity+actor,'patch','deployment','reader','--type=merge','-p','{"spec":{"replicas":1}}','--dry-run=server',deny=actor=='observer')
k(identity+'release','get','secrets',deny=True)
passed('rbac_checks',3)
target=k('get','pod','-l','app=reader','-o','jsonpath={.items[0].status.podIP}')
def probe(name):
    return k('exec',name,'--','wget','-T','2','-qO-','http://'+target+':8080/version')
assert probe('blocked')=='1'
apply(dict(apiVersion='networking.k8s.io/v1',kind='NetworkPolicy',metadata=dict(name='reader-ingress'),
    spec=dict(podSelector=dict(matchLabels=labels),policyTypes=['Ingress'],ingress=[{'from':[dict(podSelector=dict(matchLabels=dict(caller='allowed')))],'ports':[dict(port=8080,protocol='TCP')]}])))
time.sleep(3)
assert probe('allowed')=='1'
try: probe('blocked')
except RuntimeError as ex:
    assert 'exit code 1' in str(ex) or 'timed out' in str(ex),ex
else: raise RuntimeError('network policy not enforced')
assert probe('allowed')=='1'
passed('network_isolation')
def sample():
    return k('exec','allowed','--','sh','-c',
        'for i in $(seq 1 100); do wget -T 2 -qO- http://'+target+':8080/version || echo -n E; echo; sleep 0.08; done').splitlines()
with ThreadPoolExecutor() as pool:
    task=pool.submit(sample)
    time.sleep(4)
    rotate()
    versions=task.result()
assert len(versions)==100 and set(versions)=={'1','2'} and versions==sorted(versions)
passed('v1',versions.count('1'))
passed('v2',versions.count('2'))
passed('rotation_errors',0)
events=[json.loads(line) for line in run('docker','exec','dispatch-vault','cat','/tmp/events').splitlines()]
denied=sum(1 for x in events if x.get('type')=='response' and
           (x.get('error') or 'error' in ((x.get('response') or {}).get('data') or {})))
assert denied==4
passed('vault_audit_errors',denied)
Path('evidence/results.json').write_text(json.dumps(report,indent=2)+'\n')
