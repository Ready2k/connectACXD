# Working on this demo portfolio

Read [BUILD-PRINCIPLES.md](BUILD-PRINCIPLES.md) before changing a workload. Follow [finops/README.md](finops/README.md) for cost assumptions, tags and limits and [RELEASE-CHECKLIST.md](RELEASE-CHECKLIST.md) for delivery evidence.

- Keep the existing Connect Customer instance external. Design for a blank account otherwise. Keep deployable definitions, adapters and tests in source.
- Default to CloudFormation and portable, non-interactive automation. Use versioned SDK adapters for coverage gaps. Prefer documented Connect Customer capabilities.
- Use synthetic data, least privilege, explicit ownership, expiry, budget and CloudWatch Omni observability. Keep credentials and state outside source.
- Run `make check` for the FinOps starter and applicable workload checks. Distinguish proposed behaviour, static validation and live proof.
