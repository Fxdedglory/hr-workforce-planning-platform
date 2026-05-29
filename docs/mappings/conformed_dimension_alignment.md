# Conformed Dimension Alignment

## Site Alignment

| Conformed site id | Site code | HR source | ERP source | Clinical role |
|---|---|---|---|---|
| `SITE-ALACHUA` | `ALACHUA` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Manufacturing and quality operations |
| `SITE-WLAF` | `WLAF` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Biologics manufacturing and quality |
| `SITE-EP` | `EP` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Distribution, QA, shared services |
| `SITE-GLENCOE` | `GLENCOE` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Processing support |
| `SITE-NEUNK` | `NEUNK` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Germany manufacturing |
| `SITE-GLASGOW` | `GLASGOW` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Clinical/regulatory support |
| `SITE-MARTON` | `MARTON` | `adp_sites.site_id` | ERP NetSuite/SAP site id | Production support |

## Department Alignment

HR department codes are site-prefixed:

```text
<SITE_CODE>-<FUNCTION_CODE>
```

Examples:

| HR suffix | Business function | ERP department family | Clinical user role examples |
|---|---|---|---|
| `MFG` | Manufacturing Operations | `DEP-MFG` | Operators, operations managers |
| `QA` | Quality Assurance | `DEP-QA` | QA users, release reviewers |
| `LAB` | QC Laboratory | `DEP-QA` | Lab analysts, testing reviewers |
| `SUP` | Supply Chain | `DEP-SC` | Logistics and vendor coordination |
| `FIN` | Finance Planning | `DEP-FIN` | Finance users |
| `CLIN` | Clinical Operations Support | Clinical operations | Clinical reviewers, donor operations support |
| `REG` | Regulatory Compliance | Quality/regulatory | Compliance and audit users |
| `OPS` | Site Operations Leadership | Operations | Managers and site leaders |

## Worker/User Alignment

- `adp_workers.worker_id` is the HR source key.
- Clinical internal users should map by a future explicit crosswalk or by verified email.
- Manager relationships remain HR-native and should not be inferred from Clinical assignment queues.
