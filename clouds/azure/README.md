# Azure pack

Use [profile.example.json](profile.example.json). Configure the tenant UUID, subscription
UUID, expected CLI principal, existing resource group and its metadata region.
The principal is `az account show`'s `user.name`: usually a user login or an application ID.

## Read-only verification

Sign in yourself with the organization's supported identity flow, then:

```powershell
python scripts\blueprint.py preflight --environment azure-dev
python scripts\blueprint.py preflight --environment azure-dev --online
```

Online verification uses `az account show --subscription ...` and
`az group show --subscription ... --name ...`. It verifies the tenant, subscription,
principal, enabled state and group ID/location. It never runs `az account set`.

**A resource group's metadata location does not restrict the regions of its resources.**
Validate each planned resource's location and ID in the real deployment workflow.
The check does not prove write permissions, management-group policy compliance or
the identity of a separate SDK/managed-identity session.

## Deployment workflow template

1. Verify tenant/subscription and the actual job identity, not a developer's cached login.
2. Use federated workload identity; scope RBAC to the approved resource group when practical.
3. Generate Bicep/ARM what-if or a Terraform plan with the explicit subscription/group.
4. Check resource IDs, location, RBAC, public endpoints, replacement/deletion and projected cost.
5. Obtain the environment's approval; deploy only the reviewed change.
6. Verify readiness, artifact/version, authorization and functional health.
7. Document previous-version rollback and separate data recovery; redeploying code does not undo data migrations.

Group/subscription creation, RBAC changes, policy exemptions and sovereign-cloud endpoints
need separate reviewed workflows. No resources, role assignments or infrastructure are
created by selecting this pack.
