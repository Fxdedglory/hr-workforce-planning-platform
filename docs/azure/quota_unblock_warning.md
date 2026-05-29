# Quota Unblock Warning

## Why This Exists

A prior simulator deployment was blocked by App Service quota. Treat that as a
hard warning for this project: do not start an Azure deployment until quota,
region, and resource reuse have been checked.

## Required Checks

Before any future deployment:

- Confirm the active subscription.
- Confirm target region.
- Confirm App Service plan SKU availability.
- List existing App Service plans and web apps.
- Check for existing PostgreSQL servers that can be reused.
- Check storage accounts and monitoring resources before creating new ones.
- Confirm naming and owner tags.

## Inventory Commands

```powershell
az account show --output table
az appservice list-locations --sku B1 --output table
az appservice plan list --query "[].{name:name,resourceGroup:resourceGroup,location:location,sku:sku.name}" --output table
az webapp list --query "[].{name:name,resourceGroup:resourceGroup,location:location,state:state}" --output table
az postgres flexible-server list --query "[].{name:name,resourceGroup:resourceGroup,location:location,sku:sku.name}" --output table
az storage account list --query "[].{name:name,resourceGroup:resourceGroup,location:primaryLocation,sku:sku.name}" --output table
```

## Stop Conditions

Stop and resolve before provisioning if:

- App Service quota is exhausted or uncertain.
- A similar resource name already exists.
- Region or SKU is not confirmed.
- PostgreSQL need is unclear.
- Generated simulator data is staged in Git.
- Any secret value appears in source files.

## Safe Next Step After Unblock

After quota is confirmed, reuse an existing approved resource group or plan when
possible. If new resources are truly needed, document the names, region, SKU,
tags, owner, and cost expectation before creating anything.
