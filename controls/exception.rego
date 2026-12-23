package emergency
import rego.v1

default allow := false
allow if {
    input.severity == "HIGH"
    input.fix_available == false
    input.environment == "isolated-canary"
    input.egress_restricted
    input.approver == "risk-owner"
    input.requester != input.approver
    input.approval.ticket == "TEST-401"
    input.approval.artifact == input.artifact
    input.approval.finding == input.finding
    input.approval.until > time.now_ns()
    input.approval.start <= time.now_ns()
    input.approval.until - input.approval.start <= 900000000000
}
