# Failure and recovery matrix

[Overview](../README.md) · [Decision records](decisions.md) · [HTTP evidence](../rehearsal/evidence/controls.json)

## Exercised controls

| Trigger | Detection | Action | Exit criterion |
|---|---|---|---|
| Vulnerable image | Trivy reports four HIGH findings | Hold promotion, patch and rebuild | Candidate passes the same HIGH/CRITICAL filter |
| Missing signature bundle | Cosign verification fails | Stop import | Verify the signed archive with the expected key |
| Approval expires | OPA returns false for the same fixture | Refuse the exception | New independent review or patched artifact |
| Privileged workload or identity swap | Kubernetes rejects server dry run | Reject requested update | Allowed control patch succeeds |
| Invalid Vault address | One replica Ready, three HTTP 503s | Script restores prior revision | Original pod template matches and 20 checks return 200 |
| Secret version changes | Version endpoint returns v1 then v2 | Rotate synthetic KV value while probing | 44 v1 and 56 v2 reads, zero failed requests |

The expiry case tests a policy decision only. The admission tests are independent. The HTTP run sampled five requests before the change, three during failure and twenty after rollback. There was no continuous traffic measurement.

## Proposed payment incident runbook

| Trigger | First action and owner | Recovery evidence |
|---|---|---|
| Candidate authorization fails while stable succeeds | Release engineer stops traffic shift and checks configuration compatibility before rollback | Sandbox authorization and candidate read both succeed under agreed load |
| Stable and candidate both fail | SRE pauses releases and checks Vault, DNS and processor health | Shared dependency recovered, both versions independently verified |
| Timeout after possible dispatch | Payments engineer marks the attempt pending and queues reconciliation | Provider record matches exactly one local outcome, no second authorization |
| Replayed webhook or conflicting amount | Payments engineer deduplicates by event ID and quarantines conflicting events | Ledger invariant holds after replay and manual review |
| Rollback cannot read a rotated credential | Incident lead freezes changes and restores compatible access or rolls forward | Previous and active clients pass controlled tests, obsolete access revoked |

Do not declare financial recovery from HTTP status alone. Track unresolved attempts to closure and assign an owner to each exception.
