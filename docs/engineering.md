# Engineering and customer-delivery practices

Use the smallest process that protects the outcome. These are publicly established engineering
patterns, not an assertion that every large technology company uses one universal standard.

## Before implementation

- Define the user's problem, success metric, constraints and non-goals.
- Identify owners, data sensitivity, access requirements, budget and operational expectations.
- Capture material architecture decisions: context, options, trade-offs, decision and consequences.
- Prefer existing project patterns; choose reversible decisions when uncertainty is high.

## During development

- Make small, coherent changes and reviewable PRs. Separate behavior changes from unrelated cleanup.
- Keep dependencies minimal and use appropriate lockfiles; automate reviewable updates.
- Validate inputs and authorization at boundaries; use structured errors and bounded requests.
- Set timeouts, cancellation and bounded retries with backoff; do not hide failed work behind success.
- Use idempotency where retries could duplicate side effects. Plan migrations and compatibility.
- Apply a formatter/linter/type checker suited to the stack, not every tool to every repository.
- Add tests for introduced/fixed behavior; combine focused unit, integration and essential end-to-end checks.
- For UIs, test keyboard access, contrast, responsive layout, loading, errors and authorization.

## Before merging

- Show actual test/build results and remaining gaps; tests of mocked cloud responses are not live cloud proof.
- Require review for changes to IAM, secrets, migrations, authentication, deployment and safety policy.
- Check dependency vulnerabilities and license suitability; do not copy proprietary assets blindly.
- Update contracts, examples and directly related operations documentation.
- Configure required checks and reviewer rules in GitHub; a CI YAML file alone does not block merging.

## Forward-deployed/customer work

- Agree on acceptance scenarios and expected data sources before implementing the demo.
- Document source-to-business-field mappings, synthetic-versus-live data and snapshot dates.
- Keep customer configuration and data separate; never reuse one customer's scope in another project.
- Rehearse the actual hosted path with the intended user's access, not only a developer's API token.
- Use a clear go/no-go checklist, known limitations and a backup demo plan.
- Hand over owners, setup, access requests, costs, rollback and troubleshooting.

## Optional AI application checks

- Version prompts, model/deployment choices, retrieval settings and tool schemas.
- Use a representative, permission-cleared evaluation set with explicit expected behavior.
- Check grounding/citations, abstention, tool authorization and adversarial/untrusted input.
- Measure task success, failure rate, latency percentiles and token/tool costs, not just demo examples.
- Keep evaluation fixtures separate from runtime answers. Never replay fixtures as live business results.
- Test model changes before rollout; retain a rollback option and document processing/data boundaries.

## Definition of done

The requested behavior is implemented, relevant checks pass, failures are explicit, documentation
is current, and the outcome is verified in the environment claimed. List anything not verified.
Deployment, publishing and customer access are separate decisions, not automatic side effects of coding.
