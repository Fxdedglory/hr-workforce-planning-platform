# Future EDW Handoff

This repo stops at HR/workforce source-system simulation. Downstream ingestion, Snowflake, dbt, marts, and Power BI should be implemented later outside this repo.

## Future Raw/Staging Pattern

Suggested raw uniqueness:

```text
source_system + table_name + source_record_id
```

Suggested incremental watermark:

```text
updated_at, extracted_at, ingestion_batch_id
```

Suggested source freshness:

```text
metadata/generation_status.json
metadata/validation_latest.json
export manifest generated_at
```

## Future Conformed Dimensions

| Dimension | Source inputs |
|---|---|
| `dim_site` | `adp_sites`, ERP sites/plants/locations, Clinical organization/site mapping |
| `dim_department` | `adp_departments`, `adaptive_departments`, ERP departments |
| `dim_worker` | `adp_workers`, Clinical internal users by crosswalk |
| `dim_manager` | `adp_managers`, worker hierarchy |
| `dim_job_family` | `adp_job_families`, `adp_job_profiles` |
| `dim_planning_version` | `adaptive_versions` |
| `dim_scenario` | `adaptive_scenarios` |
| `dim_fiscal_period` | `adaptive_planning_periods`, ERP accounting periods |

## Azure Seed Plan After This Contract Pass

Do not run these until explicitly approved:

```powershell
az webapp ssh --resource-group rg-teemails-portfolio-dev-wcus --name app-teemails-hr-dev
python scripts/simulator_generator.py --output-root /home/site/wwwroot/data/synthetic --seed 42 --scale 1
python scripts/validate_hr_data.py --output-root /home/site/wwwroot/data/synthetic
python scripts/export_source_batches.py --output-root /home/site/wwwroot/data/synthetic --export-root /home/site/wwwroot/data/synthetic/exports --batch-id azure_seed_hr_20260529
```

After seeding, validate:

```text
https://teemails.com/HR
https://teemails.com/HR/api/health
```
