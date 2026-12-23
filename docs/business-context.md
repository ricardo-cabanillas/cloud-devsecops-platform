# Business context · Checkout during a sales campaign

[Overview](../README.md) · [Decisions](decisions.md) · [Incident matrix](failure-matrix.md) · [Launch review](production-readiness.md)

A retailer wants to change payment routing before a promotion. The checkout adapter needs a credential to reach the processor. A configuration change can leave the API listening on its port while it can no longer obtain that credential.

**Decision for the release lead** — Keep the existing checkout path serving traffic until the candidate proves it can read a scoped test secret and complete a sandbox authorization. If the stable path also fails, pause new authorizations and keep order status available where verified.

## Follow one order

| Point of failure | What the shopper sees | What the team does |
|---|---|---|
| The adapter cannot read credentials before sending the request | “Payment unavailable. Please try again later.” | Record that no request was sent. Stop promotion and restore the last compatible configuration. |
| The processor might have accepted the request before the connection dropped | “We’re checking your payment. Please don’t submit it again.” | Preserve the attempt ID. Query the provider and reconcile the outcome before permitting another charge. |
| Authorization is confirmed but the receipt is delayed | “Payment approved. Your receipt is on the way.” | Retry notification delivery independently. Never create another authorization for a missing receipt. |

A release rollback changes software state. The provider may still have a valid authorization. The payments team owns reconciliation even after the service recovers.

## What would justify reopening checkout?

Compare candidate and stable versions for authorization success, excluding explicit issuer declines from infrastructure errors. Track the count and oldest age of unresolved attempts, duplicate charges per order and provider latency. Break down by version and processor without adding customer identifiers to metric labels. Agree on thresholds and observation windows with the payments owner before the rollout.

## Evidence boundary

The [reader](../app.py) reads a synthetic Vault value and returns its version. The [test client](../controls/run.py) calls it through a Kubernetes Service. No order store, payment processor, money movement or customer traffic was involved. The shopper messages, traffic split and business metrics above are design proposals.
