# Final Azure Deployment Execution Plan

## Purpose

This is the final execution checklist for a future Azure App Service deployment
of the HR Workforce Planning source simulator. It is intentionally
planning-only and does not provision resources.

## Deployment Readiness Gate

Complete these local checks before any Azure action:

```powershell
.\.venv\Scripts\python.exe scripts\simulator_generator.py --output-root data\synthetic --seed 42 --scale 1
.\.venv\Scripts\python.exe scripts\validate_hr_data.py --output-root data\synthetic
.\.venv\Scripts\python.exe scripts\export_source_batches.py --output-root data\synthetic --export-root data\synthetic\exports --batch-id deploy_readiness
.\.venv\Scripts\python.exe scripts\run_continuous_generation.py --output-root data\synthetic --export-root data\synthetic\exports --seed 42 --scale 1 --cycles 1 --interval-seconds 1
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe scripts\preflight_check.py
cd app\frontend
npm run build
cd ..\..
```

Expected result:

- Validation passes with zero errors.
- Tests pass without PostgreSQL being required.
- Frontend build succeeds.
- Preflight reports no forbidden files, generated staged data, or secrets.
- Generated CSV/export/metadata files remain ignored.

## Azure Inventory Commands

Run these commands to inspect the subscription before creating or reusing any
resource:

```powershell
az account show --output table
az group list --query "[].{name:name, location:location}" --output table
az resource list --query "[?contains(name, 'hrwf') || contains(name, 'hr-workforce')].{name:name,type:type,resourceGroup:resourceGroup,location:location}" --output table
az appservice plan list --query "[].{name:name,resourceGroup:resourceGroup,location:location,sku:sku.name,workers:numberOfWorkers}" --output table
az webapp list --query "[].{name:name,resourceGroup:resourceGroup,location:location,state:state,host:defaultHostName}" --output table
az postgres flexible-server list --query "[].{name:name,resourceGroup:resourceGroup,location:location,version:version,sku:sku.name}" --output table
az storage account list --query "[].{name:name,resourceGroup:resourceGroup,location:primaryLocation,sku:sku.name}" --output table
az resource list --resource-type microsoft.insights/components --query "[].{name:name,resourceGroup:resourceGroup,location:location}" --output table
```

Stop if a matching resource already exists and ownership is unclear.

## Quota Checks

Before provisioning later:

- Confirm App Service quota in the selected subscription and region.
- Confirm the App Service SKU and region are available.
- Check existing App Service plans for reuse.
- Confirm database and storage needs before creating separate resources.
- Review `docs/azure/quota_unblock_warning.md`.

Helpful inspection commands:

```powershell
az provider show --namespace Microsoft.Web --query "registrationState" --output table
az appservice list-locations --sku B1 --output table
az appservice plan list --query "[].{name:name,resourceGroup:resourceGroup,location:location,sku:sku.name}" --output table
```

## Packaging Shape

Preferred startup command:

```text
python scripts/start_app_service.py
```

Recommended app settings:

```text
SIMULATOR_ENV=azure_app_service
SIMULATOR_STORAGE_BACKEND=csv
SIMULATOR_SERVE_FRONTEND=true
SIMULATOR_FRONTEND_DIST=app/frontend/dist
SIMULATOR_REQUIRE_CONFIRMATION=true
SIMULATOR_CORS_ORIGINS=https://<future-app-name>.azurewebsites.net
```

Use PostgreSQL only when a database is already approved:

```text
SIMULATOR_STORAGE_BACKEND=postgresql
SIMULATOR_DATABASE_URL=<App Service secret setting>
```

## Deployment Stop Conditions

Stop before deployment if:

- App Service quota is not confirmed.
- Existing resources with similar names are found.
- `SIMULATOR_DATABASE_URL` would need to be committed or pasted into source.
- Generated CSV/export/metadata files are staged.
- Frontend build output is missing for same-origin App Service hosting.
- Preflight fails.

## Post-Deployment Smoke Targets

After a future deployment, validate:

```text
GET /api/health
GET /api/simulator/config
GET /api/dashboard/summary
GET /api/monitoring/source-freshness
GET /
```

The health payload should show the expected storage backend, version, build
metadata, and `data_status`.
