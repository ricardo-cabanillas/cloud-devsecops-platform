"""Local rotation probe. Expose only the KV version, never the credential."""
import json,os,urllib.request as http
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

def vault(path,token=None,data=None):
    req=http.Request(os.environ['VAULT_ADDR']+'/v1/'+path,
        data=json.dumps(data).encode() if data else None,
        headers={'X-Vault-Token':token} if token else {})
    with http.urlopen(req,timeout=2) as r:
        return json.load(r)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/version':
            self.send_error(404)
            return
        try:
            with open('/identity/jwt') as f:
                auth=vault('auth/jwt/login',data={'role':'reader','jwt':f.read()})
            record=vault('secret/data/demo',auth['auth']['client_token'])['data']
            if not record['data']['key']:
                raise ValueError()
            body=str(record['metadata']['version']).encode()
        except Exception:
            self.send_error(503)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)
ThreadingHTTPServer(('',8080),Handler).serve_forever()
