# Google Cloud pack

Use [profile.example.json](profile.example.json). Configure project ID **and number**,
expected active CLI principal, region and exact resource names such as
`projects/example-project/locations/us-central1/services/example`.

## Read-only verification

Sign in yourself, then:

```powershell
python scripts\blueprint.py preflight --environment gcp-dev
python scripts\blueprint.py preflight --environment gcp-dev --online
```

Online verification reads CLI configuration, active accounts and project metadata with an
explicit `--project`. It checks principal, project ID/number and ACTIVE state.
It does not change the default project or create service-account keys.

CLI authentication and Application Default Credentials are separate. This verifies the
**CLI context only**, not ADC or a Cloud Run runtime service account. Token-file overrides,
credential overrides and impersonation are refused in v0.1 rather than incorrectly declaring
the active account the effective caller. Add a tested, explicit impersonation workflow if needed.

Static resource-name checks reject another project and conflicting locations/regions.
The preflight does not look up individual resources, service regions or write permissions.
Project/folder/organization provisioning requires a separate administrative workflow.

## Deployment workflow template

1. Verify project ID/number and the actual builder/deployer/runtime identities.
2. Use attached service identities or workload federation, never exported service-account keys.
3. Scope source buckets, Artifact Registry, datasets, secrets and service permissions explicitly.
4. Build/test a versioned artifact; review Terraform plan or provider-specific change preview.
5. Require approval for production, IAM changes, public access, data migration and deletion.
6. Deploy the exact artifact, verify its digest/revision, then explicitly check live traffic.
7. Smoke-test authentication, actual data access and persistence; a health endpoint alone is insufficient.
8. Retain rollback artifacts and document which data changes are not reversible.

Cloud Run, GKE and other service implementations are application-specific additions.
Selecting this pack does not enable APIs, create projects, deploy resources or incur runtime costs.
