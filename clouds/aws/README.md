# AWS pack

Use [profile.example.json](profile.example.json) through the root configuration command.
Replace the account ID, **assumed role name**, SSO CLI profile and exact resource ARNs.
Use separate named environments for separate accounts, roles or regions.

## Read-only verification

Sign in yourself using your organization's SSO procedure, then:

```powershell
python scripts\blueprint.py preflight --environment aws-dev
python scripts\blueprint.py preflight --environment aws-dev --online
```

Online verification calls only `aws sts get-caller-identity` with an explicit CLI profile
and region. It rejects another account, another assumed role, IAM users and root.
It does not modify your default AWS configuration or create keys.

Exact resource ARNs are checked for compatible encoded account/region. This is not proof
of ownership or existence. S3 ARNs omit both: check bucket ownership/region in a reviewed
service-specific deployment workflow. Cross-account resources and non-commercial partitions
are intentionally outside v0.1 support.

## Deployment workflow template

1. Resolve an explicit environment and verify STS identity inside the CI job.
2. Use a least-privilege, short-lived assumed role via GitHub OIDC or your delivery system.
3. Constrain role trust to the intended repository/ref/environment; never wildcard all repositories.
4. Generate the applicable CloudFormation/CDK/Terraform plan or change set.
5. Review resource ARNs, IAM changes, deletion/replacement, public access and cost.
6. Require production approval before executing that specific reviewed plan/change set.
7. Verify the deployed artifact, endpoint authorization and a real functional smoke test.
8. Keep a previous artifact/change-set recovery procedure and explicit data-backup strategy.

This pack is a scope/workflow template, not executable IaC for an unspecified application.
No cloud-mutating command is provided by the blueprint CLI. Application-specific deployment
code must implement its resource boundary and be tested against a sandbox first.
