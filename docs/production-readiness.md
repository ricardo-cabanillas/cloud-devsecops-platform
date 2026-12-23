# Production readiness review

**Decision — Hold live payments.** The local evidence supports a technical review. The following items require separate proof before a live rollout. Owners are proposed roles.

| Area | Evidence available | Required proof before release | Owner |
|---|---|---|---|
| Software supply chain | [SBOM](../rehearsal/evidence/sbom.json), scan and local archive checks | Trusted CI signer, immutable registry digest, verified provenance, deny unsigned artifacts in cluster | Platform |
| Identity | [Vault checks](../rehearsal/evidence/results.json), [OIDC template](../cloud/github-vault-role.example.json) | Run hosted workflow with issuer, audience, repository and branch restrictions. Deny an untrusted job. Verify TLS, HA Vault, revocation and durable audit export | Security |
| Exceptions | [Seven denials and one allow](../rehearsal/evidence/controls.json) | Authenticated approver, immutable ticket, actual egress enforcement, time-bound review and alert on overdue exceptions | Risk owner |
| Deployment | [Admission rules](../controls/admission.yaml), single-node rollback | Multi-zone failover, canary isolation, compatibility with prior secrets and schema, failed rollback rehearsal | SRE |
| Payments | Conceptual flow only | Processor sandbox tests for timeout after acceptance, replay, duplicate webhook, reversal and reconciliation. Verify exactly one final outcome per attempt | Payments |
| Monitoring | Snapshot dashboard and HTTP batches | Live success, latency and unresolved-payment alerts by release. Set thresholds with business owners. Exercise paging and escalation under load | On-call lead |
| Data handling | Synthetic values only | Review payment data scope, tokenization, retention, access and log redaction with the responsible compliance team | Security and compliance |

## Release meeting

1. Attach the candidate digest, previous compatible revision, scan timestamp, approval record and rollback owner.
2. Verify provider sandbox evidence and compare stable and candidate health. Hold if outcomes are ambiguous, the rollback path is unverified or telemetry is unavailable.
3. Record the decision and observation window. After rollback, separately close the application incident and the outstanding payment queue.

No cloud deployment, compliance assessment, availability guarantee or production recovery target is claimed.
