# Medicare Drug Catalog Auto-Alignment Tool

## Project Overview

**med-insurance-catalog-aligner** — An automated alignment tool for Medicare drug catalog mapping. Connects HIS drug dictionaries with Medicare catalogs, using a fuzzy matching engine to automatically align drug codes and output candidate mapping tables with confidence scores. Designed for Medicare administrators and hospital IT drug management staff.

## Core Features

- **HIS Data Loading**: Supports JSON/CSV format HIS drug dictionary import
- **Medicare Catalog Loading**: Supports JSON/CSV format Medicare catalog import
- **Fuzzy Matching Engine**: Intelligent matching based on edit distance and specification keyword extraction
- **Confidence Scoring**: Comprehensive scoring based on name, specification, and manufacturer match quality
- **Ledger Management**: SQLite storage for alignment history with traceable queries
- **CLI/API Dual Interface**: Both command-line and REST API access

## Tech Stack

- Python 3.10+
- SQLite (ledger storage)
- RapidFuzz (fuzzy matching)
- Click (CLI framework)
- FastAPI (API service)

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Prepare Data Files

Ensure HIS drug dictionary and Medicare catalog files are in correct format (JSON/CSV supported):

**HIS Drug Dictionary JSON Example:**
```json
[
  {
    "code": "HIS001",
    "name": "Amoxicillin Capsules",
    "spec": "0.25g*24 capsules",
    "company": "North China Pharmaceutical Co., Ltd."
  }
]
```

**Medicare Catalog JSON Example:**
```json
[
  {
    "medicare_code": "MED001",
    "name": "Amoxicillin Capsules",
    "spec": "0.25g*24 capsules/box",
    "dosage_form": "Capsule",
    "company": "North China Pharmaceutical Co., Ltd."
  }
]
```

### CLI Usage

```bash
# Align HIS drugs with Medicare catalog
python -m src.cli align --his-input data/sample_his_drugs.json --medicare-input data/sample_medicare_drugs.json --threshold 0.8

# Query existing alignment results
python -m src.cli query --his-code HIS001

# Statistics on alignment status
python -m src.cli stats
```

### API Service

```bash
python -m src.api
```

Visit `http://localhost:8000/docs` to view the Swagger API documentation.

## CLI Command Reference

### align — Batch Alignment Command

**Command Format:**
```bash
python -m src.cli align --his-input <his_file> --medicare-input <medicare_file> [options]
```

**Main Parameters:**

| Parameter | Description | Required |
|-----------|-------------|----------|
| `--his-input` | HIS drug dictionary file path (JSON/CSV) | Yes |
| `--medicare-input` | Medicare catalog file path (JSON/CSV) | Yes |
| `--threshold` | Confidence threshold (0.0–1.0), default 0.8 | No |
| `--output` | Result output file path, defaults to ledger | No |
| `--format` | Output format (json/csv/excel), default json | No |
| `--progress` | Show progress bar, enabled by default | No |
| `--log-level` | Log level (DEBUG/INFO/WARNING/ERROR) | No |

**Usage Examples:**

```bash
# Basic alignment
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json

# High-threshold precise matching
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json --threshold 0.95

# Low-threshold for more candidates
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json --threshold 0.6

# Export as CSV
python -m src.cli align --his-input data/his_drugs.json --medicare-input data/medicare.json --format csv --output results.csv
```

**Output Example:**
```
[INFO] Loaded HIS drugs: 20 records
[INFO] Loaded Medicare catalog: 20 records
[INFO] Starting alignment...
[INFO] Alignment complete: High confidence 15, Medium confidence 3, Low confidence 2
[INFO] Results saved to ledger.db
```

### query — Query Command

**Command Format:**
```bash
python -m src.cli query --his-code <code>
```

**Main Parameters:**

| Parameter | Description | Required |
|-----------|-------------|----------|
| `--his-code` | HIS drug code | Yes |
| `--verbose` | Show detailed information | No |

**Usage Examples:**

```bash
# Query single drug alignment result
python -m src.cli query --his-code HIS001

# Show detailed information
python -m src.cli query --his-code HIS001 --verbose
```

**Output Example:**
```
HIS Code: HIS001
Drug Name: Amoxicillin Capsules
Recommended Medicare Code: MED001
Confidence: 0.92 (High)
Match Basis: Exact name match, similar specifications
```

### stats — Statistics Command

**Command Format:**
```bash
python -m src.cli stats
```

**Usage Example:**

```bash
# View alignment statistics
python -m src.cli stats
```

**Output Example:**
```
========== Alignment Statistics ==========
Total HIS Drugs: 20
Aligned: 18
Unmatched: 2
------------------------------
High Confidence (≥0.8): 15 records
Medium Confidence (0.6–0.8): 2 records
Low Confidence (<0.6): 1 record
------------------------------
Total Ledger Records: 156
```

### manual-override — Manual Correction Command

**Command Format:**
```bash
python -m src.cli manual-override --his-code <code> --medicare-code <code>
```

**Usage Example:**

```bash
# Manually correct alignment result
python -m src.cli manual-override --his-code HIS001 --medicare-code MED002
```

**Output Example:**
```
[INFO] Manual correction mapping for HIS001 recorded to ledger
[INFO] Original match: MED001 -> New match: MED002
```

### Other Commands

```bash
# View help
python -m src.cli --help

# View version
python -m src.cli --version

# Enable debug logging
python -m src.cli align --his-input data/his.json --medicare-input data/med.json --log-level DEBUG
```

## FAQ

### Q1: What if alignment results are empty?

**A:** Check the following:
1. Confirm HIS drug and Medicare catalog file formats are correct
2. Try lowering the `--threshold` (e.g., set to 0.6)
3. Check if drug names contain special characters or encoding differences
4. Use `--log-level DEBUG` to view detailed logs

### Q2: How to handle inconsistent specification units?

**A:** The tool has built-in specification unit normalization, supporting the following conversions:
- 0.5g = 500mg
- 10ml = 10mL
- 1L = 1000mL

For special units, extend conversion rules in `src/unit_normalizer.py`.

### Q3: How to view all available parameters?

**A:** Use `--help` to view full help:
```bash
python -m src.cli align --help
```

### Q4: How to incrementally align only new data?

**A:** Use incremental alignment to avoid duplicate processing:
```bash
python -m src.cli align --his-input data/new_his.json --medicare-input data/new_medicare.json --incremental
```

### Q5: How are confidence levels divided?

**A:** Confidence is divided into three levels:

| Level | Threshold | Description |
|-------|-----------|-------------|
| High | ≥ 0.8 | Name, specification, and manufacturer all highly similar — safe to use directly |
| Medium | 0.6–0.8 | Partial match — manual confirmation recommended |
| Low | < 0.6 | Low match — manual review required |

### Q6: How to export alignment results?

**A:** Multiple export formats are supported:

```bash
# JSON format
python -m src.cli align --format json --output result.json

# CSV format
python -m src.cli align --format csv --output result.csv

# Excel format
python -m src.cli align --format excel --output result.xlsx
```

### Q7: How to view ledger history records?

**A:** Query via API:

```bash
curl http://localhost:8000/query/HIS001
```

Or use the `stats` command in CLI to view aggregated statistics.

### Q8: What data formats are supported?

**A:** The following formats are supported:
- **JSON**: Standard JSON array, each record as an object
- **CSV**: Comma-separated, must include a header row

UTF-8 encoding is recommended.

## Directory Structure

```
med-insurance-catalog-aligner/
├── README.md
├── requirements.txt
├── .gitignore
├── buymeacoffee.png
├── src/
│   ├── __init__.py
│   ├── cli.py          # CLI entry point
│   ├── api.py          # FastAPI interface
│   ├── models.py       # Data models
│   ├── engine.py       # Alignment engine
│   ├── matcher.py      # Fuzzy matcher
│   ├── scorer.py       # Confidence calculator
│   ├── normalizer.py   # Normalization engine
│   ├── ledger.py       # Ledger storage
│   └── db/             # Database related
├── data/
│   ├── sample_his_drugs.json
│   └── sample_medicare_drugs.json
└── tests/
```

## Use Cases

- **IT Department**: Batch align HIS drug dictionaries with Medicare catalogs, reducing manual review workload
- **Medicare Office**: Quickly locate suspicious mapping discrepancies and generate appeal materials
- **System Integration**: Serve as middleware for real-time mapping consistency validation

## Applicable Roles

- Hospital IT Department Drug Administrator
- Medicare Office Administrator
- HIS System Integration Engineer
