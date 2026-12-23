package release
import rego.v1

default allow := false
allow if {
    input.kind == "Deployment"
    input.metadata.namespace == "dispatch"
    input.metadata.name == "reader"
    p := input.spec.template.spec
    p.automountServiceAccountToken == false
    p.serviceAccountName == "reader"
    count(p.containers) == 1
    c := p.containers[0]
    startswith(c.image, "local/reader:")
    c.imagePullPolicy == "Never"
    c.securityContext.allowPrivilegeEscalation == false
    c.securityContext.readOnlyRootFilesystem == true
    c.securityContext.capabilities.drop == ["ALL"]
    c.securityContext.runAsNonRoot == true
    c.securityContext.privileged == false
    p.securityContext.seccompProfile.type == "RuntimeDefault"
}
