# No Duplicate Resource Strategy

## Purpose

Future Azure work should avoid accidental duplicate resources, quota exhaustion, and confusing parallel environments.

## Naming Convention

Use a consistent naming shape when resources are eventually created:

```text
hrwf-{environment}-{region}-{component}
```

Examples:

```text
hrwf-dev-eastus-app
hrwf-dev-eastus-plan
hrwf-dev-eastus-pg
hrwf-dev-eastus-storage
hrwf-dev-eastus-ai
```

The exact region and suffix should be confirmed before provisioning.

## Reuse Checks

Before creating any resource later:

- List existing resource groups matching the project prefix.
- List existing App Service plans in the target region.
- Check quota for the target SKU.
- Treat the prior ERP simulator App Service quota blocker as a stop-and-check warning before creating anything.
- Check whether an existing plan can host the simulator safely.
- Check whether a PostgreSQL server already exists for this portfolio environment.
- Check whether existing storage can be reused without mixing unrelated data.
- Confirm tags and owner metadata.

## Suggested Tags

| Tag | Example |
| --- | --- |
| `project` | `hr-workforce-planning-platform` |
| `environment` | `dev` |
| `owner` | portfolio owner |
| `purpose` | source-system-simulator |
| `cost-center` | portfolio |

## Stop Conditions

Stop before provisioning if:

- App Service quota is unavailable.
- A matching resource already exists and ownership is unclear.
- Region or SKU is not confirmed.
- Required app settings are not known.
- Secret handling has not been decided.
- The repository contains generated data or secrets.
