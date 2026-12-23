# Architecture decision records

[Overview](../README.md) · [Launch review](production-readiness.md)

## ADR 01 · Separate artifact trust from vulnerability policy

**Accepted for the rehearsal.** A valid signature identifies an artifact under a particular trust key. Package risk changes over time. Check both before promotion. The [baseline](../rehearsal/evidence/original.txt) had four HIGH package findings. The [candidate](../rehearsal/evidence/patched.txt) passed the HIGH/CRITICAL filter.

**Alternative considered** — A critical-only gate would have cleared the original image. A stricter gate adds review work when fixes are unavailable. Record the scanner database, digest, severity policy and decision together. Rescan the rollback candidate as well.

**Remaining work** — The local ephemeral key tests the mechanism. Require an independently trusted signer and enforce the approved digest at admission.

## ADR 02 · Limit exceptions to a specific artifact and environment

**Policy tested with fixtures.** Allow a temporary HIGH exception only for the isolated canary with a matching finding and artifact, declared restricted egress, separate requester and approver, no fix available and a valid ticket. Deny production. The [OPA policy](../controls/exception.rego) evaluates supplied attributes. The six-second example accelerates expiry testing.

**Alternative considered** — A global severity override would also admit unrelated builds. The narrow rule costs more to administer. Approval identity and compensating controls must come from trusted systems. Re-evaluate before promotion and revoke live access separately when required. Expiration alone does not evict a running pod.

## ADR 03 · Verify the application path before shifting traffic

**Rollback tested locally. Canary routing proposed.** A TCP probe cannot confirm a Vault read. Keep a cheap local check and add a synthetic request through the candidate Service with an isolated credential. Compare errors on the stable path before undoing a release. If both paths fail, investigate shared dependencies first.

**Alternative considered** — Calling a shared provider on every readiness check could remove all replicas during one provider outage. An independent probe needs an owner and a reliable signal. The local script uses three consecutive 503s, an experimental trigger. It assumes the previous template is compatible.

## ADR 04 · Preserve payment identity across recovery

**Proposed.** Persist the payment attempt before dispatch. Bind one idempotency key to the order, amount and currency. If the provider outcome is uncertain, reconcile by provider reference or supported lookup. Keep a pending state and escalate unresolved attempts.

**Alternative considered** — A fresh retry after timeout could create a duplicate charge. Reconciliation adds storage, operational queues and support work. Validate provider-specific key retention, replay rules and webhook ordering before implementation.
