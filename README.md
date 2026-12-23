# Cloud DevSecOps Platform

**Checkout after a rollback** · A payment release review grounded in a local Kubernetes failure drill.

During a sales campaign, a new release loses access to a credential. The API recovers after rollback. Can the shopper safely try again?

**The deciding fact is whether the processor could have received the request.** If the outcome is unknown, keep the payment pending and reconcile it before another attempt.

[Business context](docs/business-context.md) · [Architecture decisions](docs/decisions.md) · [Failure and recovery matrix](docs/failure-matrix.md) · [Production readiness](docs/production-readiness.md)

| Local observation | Result |
|---|---|
| Readiness during a bad Vault configuration | 1/1 Ready while three requests returned HTTP 503 |
| Scripted rollback | 3.56 s to first verified HTTP 200 after starting undo |
| Recovery checks | 20 of 20 succeeded, including that first 200 |

The [recorded requests](rehearsal/evidence/controls.json) read a synthetic secret. Payment processing and reconciliation are proposed designs. No payment traffic was tested.

![Checkout decision after a rollback](docs/checkout.svg)

## Engineering evidence

The release drill below covers artifact review, exception handling and configuration recovery. The original rotation exercise and its evidence follow.

## Release controls and recovery

![Kubernetes release controls and rollback](controls/recovery.svg)

1. **Supply chain.** The [original scan](rehearsal/evidence/original.txt) showed four HIGH package findings. The [rebuilt candidate](rehearsal/evidence/patched.txt) passed the HIGH/CRITICAL filter. The replay signed and verified the rebuilt archive, repeated RBAC and network checks and [rotated a synthetic secret](rehearsal/evidence/results.json) before fault injection.
2. **Emergency release.** A synthetic unpatched HIGH finding qualified for a six-second OPA exception in an isolated canary. Seven negative cases covered expiration, another artifact, critical severity, an available fix, self-approval, production and missing egress controls. These are test inputs. OPA does not authenticate the requester or enforce egress here. No unpatched artifact was promoted. Separately, Kubernetes admission rejected privilege and identity changes in server dry runs. The binding covers Deployments in dispatch only.
3. **Runtime recovery.** A bad Vault endpoint left one updated replica Ready. The [script](controls/run.py) observed five baseline successes, three consecutive 503 responses via ClusterIP, then issued rollout undo and verified the original pod template. [HTTP batches and timings](rehearsal/evidence/controls.json) show 3.56 s from starting undo to checking the first 200 and 8.07 s from starting the change. Both include polling and deliberate waits. This is one single-node observation, not an RTO guarantee. Twenty recovery probes include the first success. No continuous traffic measurement was made.

To repeat, use the fresh cluster setup below through network policy installation, then run `bash controls/repeat.sh` in a disposable copy excluding rehearsal/. Keep the original evidence. Run without Python optimization so assertions execute. Recheck the image counts before reusing the illustration. The wrapper consolidates the commands exercised individually. The dashboard covers the rotation run, while rollback timings live in JSON. Use the cleanup procedure below.

## Original rotation exercise

Can a team rotate a workload secret while keeping release permissions narrow? This repository tests that question on a disposable, single-node Kubernetes cluster. All credentials and traffic are synthetic.

![Release and runtime boundaries](diagram.svg)

## Release decision

The [baseline](evidence/baseline/image.txt) passed local signature verification. A separate HIGH/CRITICAL review returned 42. One CVE affected three BusyBox packages and another affected sqlite-libs. After package updates the [candidate](evidence/image.txt) passed the [direct rescan](evidence/rescan.txt). The scan is a point-in-time check. Other findings remain in the SBOM. Each image was signed independently and exercised in its own namespace lifecycle.

## Evidence from two local runs

| Check | Observation | Limit |
|---|---|---|
| [Baseline build](evidence/baseline/timing.json) | 11.901 s build/export and 3.389 s scan, key generation and signature checks | One wall-clock sample, excludes cluster import |
| [Candidate](evidence/timing.json) | 0.512 s export of an existing image and 2.639 s scan and signing checks | Excludes patch build and separate promotion scan |
| [Image review](evidence/review.json) | Four HIGH package findings across two distinct CVEs, zero CRITICAL in the direct scan | Strict promotion check returned 42. Local rehearsal allowed HIGH |
| Archive | Cosign accepted a signed Docker archive and rejected a missing bundle | Ephemeral local key, offline verification, no transparency log |
| Workload | OPA accepted the intended Deployment and rejected a privileged variant | Preflight only, not admission enforcement |
| API server | Observer patch denied, release patch allowed, Secret list denied to release | Server-side dry runs with impersonation |
| Network | Same caller reached the endpoint before ingress policy and failed afterward. Authorized caller still succeeded | One pod IP, TCP 8080, no egress test |
| Vault | Wrong subject and audience returned 400. Wrong path and expired token returned 403. Four audit errors counted | Six-second Vault TTL for the expiry test |
| [Rotation](evidence/results.json) | 44 reads on v1 and 56 on v2 with zero failed probes | Sequential HTTP requests, fresh login per request, same pod |
| [Dashboard](dashboard.json) | Grafana queried the v2 count through Prometheus | Snapshot gauges, not continuous production monitoring |

The reader fetches a synthetic KV value and returns only its version. This does not prove downstream database acceptance, invalidation of v1, or a service availability target. A deployment patch can indirectly change what a workload reads. Before delegating that permission, enforce trusted image digests, identities, command and volume constraints at admission. Restrict network egress and protect the release controller.

## Reproduce in an isolated Linux environment

Use a fresh disposable Docker Engine with direct bridge connectivity. Never point this at shared infrastructure. Requires kind, kubectl, Bash, Python 3.10+, OpenSSL, Cosign 2.6.1, Trivy 0.77.0 and OPA 1.23.3. Inspect the pinned network agent manifest before installing it. It runs privileged on the test node.

```bash
export KUBECONFIG="$(mktemp -d)/config"
kind create cluster --name rc-sec --image kindest/node:v1.33.1 --wait 130s
docker pull busybox:1.37
docker pull registry.k8s.io/networking/kube-network-policies:v0.7.0
kind load docker-image busybox:1.37 registry.k8s.io/networking/kube-network-policies:v0.7.0 --name rc-sec
curl -fsSL https://raw.githubusercontent.com/kubernetes-sigs/kube-network-policies/v0.7.0/install.yaml -o "$KUBECONFIG.net"
echo "7c64b8b4de2d634a9383b5b491a07bcabe84eec0cbcb04643f910a9aeddc1987  $KUBECONFIG.net" | sha256sum -c -
sed 's/:v0.6.0/:v0.7.0/' "$KUBECONFIG.net" | kubectl apply -f -
kubectl -n kube-system rollout status ds/kube-network-policies
bash release.sh
base=$(cat evidence/image.txt)
# Stage the baseline in a disposable cluster only. Archive its evidence before rerunning.
python3 verify.py
mkdir -p evidence/baseline
cp evidence/{results.json,sbom.json,timing.json,image.txt} evidence/baseline/
bash promotion.sh "$base"
```

If review identifies the same packages, rebuild in the same isolated engine. Remove only the disposable dispatch namespace and Vault instance created above. The candidate step does not reuse the baseline signature.

```bash
test "$(kubectl config current-context)" = kind-rc-sec || exit 1
docker build -f candidate.Dockerfile --build-arg BASE="$base" -t local/reader:patched .
bash promotion.sh local/reader:patched >evidence/rescan.txt || exit 1
kubectl delete ns dispatch --wait=true
docker rm -fv dispatch-vault
CANDIDATE=local/reader:patched bash release.sh
python3 verify.py
python3 monitor.py
python3 figure.py
```

A blocked promotion exits 42. Other nonzero codes are tool failures. Review [the SBOM](evidence/sbom.json) and rerun the direct image check with an updated database. Results can change. The SBOM includes additional severity sources. Use the direct Trivy image report for the gate. The dashboard is available at http://127.0.0.1:3339/d/release-test while running. Use a clean cluster for each run.

## Trust boundaries

The harness uses local administrator privileges to set up the test. Vault runs in dev mode on a private Docker bridge over HTTP and validates JWTs with the cluster public key. Use TLS, durable audit storage, managed signing keys and issuer key discovery outside this lab. Never expose this setup. The local CI checks and release rehearsal are separate. The GitHub workflow checks source and build only, with read-only permissions.

The [GitHub OIDC role](cloud/github-vault-role.example.json) is an untested integration template. Use a separate Vault JWT mount bound to the GitHub issuer, substitute repository identifiers, protect the production environment, and grant id-token write only to a reviewed release job. No hosted workflow, cloud tenant or production deployment was used.

## Cleanup

On the dedicated test engine only, run `docker rm -fv dispatch-vault dispatch-grafana dispatch-prom dispatch-metrics`, then `docker network rm dispatch-monitor` and `kind delete cluster --name rc-sec`. Dispose of the test engine and temporary data.
