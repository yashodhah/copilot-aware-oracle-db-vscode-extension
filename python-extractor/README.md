# Oracle Schema Extractor

Python tool to extract Oracle database schema DDL files for the Database-Aware Copilot VS Code extension.

## Features

- Extracts all Oracle database objects: tables, views, procedures, functions, packages, indexes, triggers
- Uses DBMS_METADATA for clean, formatted DDL
- Organizes output into categorized folders
- Retry logic for transient errors
- Configurable via JSON and environment variables
- Comprehensive logging
- Dry-run mode for testing

## Requirements

- Python 3.9+
- Access to Oracle database
- Oracle database credentials

## Installation

1. Install dependencies:

```bash
cd python-extractor
pip install -r requirements.txt
```

2. Configure database connection:

```bash
# Copy example files
cp config.json.example config.json
cp .env.example .env

# Edit config.json with your database details
nano config.json

# Edit .env with your credentials (DO NOT COMMIT THIS FILE)
nano .env
```

## Configuration

### config.json

```json
{
  "oracle": {
    "host": "localhost",
    "port": 1521,
    "service_name": "ORCLPDB1",
    "schema": "YOUR_SCHEMA"
  },
  "output": {
    "base_path": "../vscode-extension/schema-data",
    "categories": ["tables", "views", "procedures", "functions", "packages", "indexes", "triggers"]
  },
  "extraction": {
    "include_indexes": true,
    "include_triggers": true,
    "max_retries": 3,
    "timeout_seconds": 30
  }
}
```

### .env

```
ORACLE_USER=your_username
ORACLE_PASSWORD=your_secure_password
```

**Important**: Never commit the `.env` file to version control!

## Usage

### Basic Extraction

```bash
python src/main.py
```

### Advanced Options

```bash
# Override schema
python src/main.py --schema MY_SCHEMA

# Skip certain categories
python src/main.py --skip-categories indexes triggers

# Dry run (don't write files)
python src/main.py --dry-run

# Custom output directory
python src/main.py --output /path/to/output

# Debug logging
python src/main.py --log-level DEBUG

# Custom config file
python src/main.py --config my-config.json
```

### Example Workflow

```bash
# 1. Test connection with dry run
python src/main.py --dry-run

# 2. Extract only tables and views
python src/main.py --skip-categories procedures functions packages indexes triggers

# 3. Full extraction
python src/main.py

# 4. Check output
ls -la ../vscode-extension/schema-data/
```

## Output Structure

```
vscode-extension/schema-data/
├── tables/
│   ├── EMPLOYEES.sql
│   ├── DEPARTMENTS.sql
│   └── ...
├── views/
│   ├── EMP_DEPT_VIEW.sql
│   └── ...
├── procedures/
│   ├── UPDATE_SALARY.sql
│   └── ...
├── functions/
│   ├── GET_EMPLOYEE_NAME.sql
│   └── ...
├── packages/
│   ├── PKG_UTILITIES.sql
│   ├── PKG_UTILITIES_BODY.sql
│   └── ...
├── indexes/
│   └── ...
├── triggers/
│   └── ...
└── EXTRACTION_SUMMARY.txt
```

## DDL File Format

Each file contains:
- Header comment with object name, type, and generation timestamp
- Clean, formatted DDL from DBMS_METADATA
- SQL terminator

Example:
```sql
-- Object: EMPLOYEES
-- Type: TABLE
-- Generated: 2026-02-04T23:15:00

CREATE TABLE EMPLOYEES (
  EMPLOYEE_ID NUMBER(6) NOT NULL,
  FIRST_NAME VARCHAR2(20),
  LAST_NAME VARCHAR2(25) NOT NULL,
  ...
);
```

## Troubleshooting

### Connection Errors

**Error**: `ORA-12154: TNS:could not resolve the connect identifier`

Solution: Check `service_name` in config.json

**Error**: `ORA-01017: invalid username/password`

Solution: Verify credentials in `.env` file

### Extraction Errors

**Error**: `ORA-31603: object not found in schema`

Solution: Object doesn't exist or user lacks permissions. This is logged as a warning and extraction continues.

**Error**: `CLOB read() timeout`

Solution: This is prevented by setting `oracledb.defaults.fetch_lobs = False` in the connection module.

### Permission Issues

To extract schema metadata, your Oracle user needs:
- SELECT privilege on data dictionary views (ALL_TABLES, ALL_VIEWS, etc.)
- EXECUTE privilege on DBMS_METADATA package

Grant with:
```sql
GRANT SELECT ANY DICTIONARY TO your_user;
GRANT EXECUTE ON DBMS_METADATA TO your_user;
```

## Logging

Logs are written to `logs/extraction_YYYYMMDD_HHMMSS.log`

Log levels:
- DEBUG: Detailed extraction progress
- INFO: High-level progress (default)
- WARNING: Non-fatal issues
- ERROR: Fatal errors

## Performance

Typical extraction times:
- 100 objects: < 30 seconds
- 500 objects: 1-2 minutes
- 1000 objects: 3-5 minutes

Performance tips:
- Use `--skip-categories` to exclude unneeded objects
- Run during off-peak hours for large schemas
- Ensure good network connectivity to database

## Development

### Project Structure

```
python-extractor/
├── src/
│   ├── main.py                 # CLI entry point
│   ├── config/
│   │   └── settings.py         # Configuration loader
│   ├── database/
│   │   ├── connection.py       # Connection management
│   │   └── metadata_extractor.py  # DDL extraction logic
│   ├── output/
│   │   └── file_writer.py      # File writing
│   └── utils/
│       └── logger.py           # Logging setup
├── config.json.example
├── .env.example
├── requirements.txt
└── README.md
```

### Running Tests

```bash
# Test connection only
python -c "from src.config.settings import Config; from src.database.connection import DatabaseConnection; db = DatabaseConnection(Config()); print('✓ Connection OK' if db.test_connection() else '✗ Connection failed')"
```

## Next Steps

After extraction:
1. Verify files in `../vscode-extension/schema-data/`
2. Build the VS Code extension
3. Package the extension with bundled schema files
4. Install and test in VS Code

See `../vscode-extension/README.md` for extension setup.

## License

MIT
