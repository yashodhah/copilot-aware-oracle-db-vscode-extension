# Oracle Database Schema Copilot Extension

A complete solution for bringing Oracle database schema awareness to VS Code GitHub Copilot. This monorepo contains two components that work together to provide intelligent, context-aware assistance for database development.

## Overview

This project enables GitHub Copilot to understand and answer questions about your Oracle database schema. Instead of manually looking up table structures or writing SQL from scratch, you can simply ask Copilot and get accurate, schema-specific responses.

### Components

1. **Python Schema Extractor** (`/python-extractor`) - Connects to Oracle and extracts DDL files
2. **VS Code Extension** (`/vscode-extension`) - Copilot chat participant that reads schema files

## Architecture

```
┌─────────────────────┐
│  Oracle Database    │
│  (Your Schema)      │
└──────────┬──────────┘
           │
           │ DBMS_METADATA.GET_DDL()
           ▼
┌─────────────────────┐
│  Python Extractor   │
│  - Connects to DB   │
│  - Extracts DDL     │
│  - Writes .sql files│
└──────────┬──────────┘
           │
           │ DDL Files
           ▼
┌─────────────────────┐
│  VS Code Extension  │
│  - Indexes DDL      │
│  - Chat Participant │
│  - Context Provider │
└──────────┬──────────┘
           │
           │ @database
           ▼
┌─────────────────────┐
│  GitHub Copilot     │
│  (Schema-Aware)     │
└─────────────────────┘
```

## Quick Start

### 1. Extract Schema from Oracle

```bash
cd python-extractor

# Install dependencies
pip install -r requirements.txt

# Configure connection
cp config.json.example config.json
cp .env.example .env
# Edit config.json and .env with your database details

# Extract schema
python src/main.py
```

This creates DDL files in `vscode-extension/schema-data/`.

### 2. Build and Install Extension

```bash
cd vscode-extension

# Install dependencies
npm install

# Build and package
npm run bundle
npm run package

# Install in VS Code
code --install-extension database-schema-assistant-0.1.0.vsix
```

### 3. Use in VS Code

Open GitHub Copilot Chat and type:

```
@database show me all tables
@database explain the EMPLOYEES table
@database generate SQL to find employees in department 10
```

## Features

### Python Extractor
- ✅ Connects to Oracle using python-oracledb (Thin Mode)
- ✅ Extracts tables, views, procedures, functions, packages, indexes, triggers
- ✅ Uses DBMS_METADATA for clean DDL
- ✅ Retry logic for transient errors
- ✅ Configurable via JSON and .env
- ✅ Dry-run mode for testing
- ✅ Comprehensive logging

### VS Code Extension
- ✅ @database chat participant in Copilot
- ✅ Fast in-memory search index (< 2s for 1000 objects)
- ✅ Three commands: /find, /explain, /generate
- ✅ Smart token budget management
- ✅ Self-contained (schema bundled in extension)
- ✅ Automatic context provision to Copilot

## Use Cases

### Database Development
- **Understand Schema**: Ask about table structures, relationships, and dependencies
- **Write Queries**: Generate SELECT, JOIN, and complex queries based on actual schema
- **Explore Objects**: Find procedures, functions, and packages by name or purpose

### Code Review
- **Validate SQL**: Check if queries match the actual schema
- **Suggest Improvements**: Get optimization suggestions based on indexes and constraints

### Documentation
- **Generate Docs**: Create documentation for database objects
- **Explain Logic**: Understand complex procedures and functions

### Learning
- **New Project Onboarding**: Quickly understand an unfamiliar database
- **Best Practices**: Learn SQL patterns appropriate for your schema

## Example Conversations

**Understanding Schema:**
```
User: @database what tables are in the schema?
Copilot: Your schema contains 45 tables including:
- EMPLOYEES: Employee information
- DEPARTMENTS: Department details
- PROJECTS: Project tracking
- ...
```

**Generating Queries:**
```
User: @database generate a query to find employees who joined in 2025
Copilot: Based on your EMPLOYEES table:

SELECT employee_id, first_name, last_name, hire_date
FROM EMPLOYEES
WHERE hire_date >= TO_DATE('2025-01-01', 'YYYY-MM-DD')
  AND hire_date < TO_DATE('2026-01-01', 'YYYY-MM-DD')
ORDER BY hire_date;
```

**Explaining Objects:**
```
User: @database /explain UPDATE_SALARY
Copilot: UPDATE_SALARY is a procedure that updates employee salaries...
Parameters:
- p_employee_id (IN NUMBER): Employee ID to update
- p_new_salary (IN NUMBER): New salary amount
- p_status (OUT VARCHAR2): Operation status
```

## Project Structure

```
copilotAwareExtension/
├── python-extractor/           # Oracle schema extraction tool
│   ├── src/
│   │   ├── main.py            # CLI entry point
│   │   ├── database/          # Connection and metadata extraction
│   │   ├── output/            # File writing
│   │   └── utils/             # Logging and utilities
│   ├── config.json.example
│   ├── .env.example
│   ├── requirements.txt
│   └── README.md
│
├── vscode-extension/          # VS Code extension
│   ├── src/
│   │   ├── extension.ts       # Extension activation
│   │   ├── chatHandler.ts     # Chat participant logic
│   │   ├── schemaIndex/       # Schema indexing
│   │   └── contextProviders/  # Token budget management
│   ├── schema-data/           # Extracted DDL files (generated)
│   ├── package.json
│   ├── tsconfig.json
│   └── README.md
│
└── README.md                  # This file
```

## Workflow

### Initial Setup

1. Configure Python extractor with database credentials
2. Run extraction to generate DDL files
3. Build VS Code extension
4. Package extension with bundled schema files
5. Install extension in VS Code

### Regular Updates

When your database schema changes:

1. Re-run Python extractor
2. Rebuild and repackage extension
3. Reinstall new version in VS Code

```bash
# Quick update workflow
cd python-extractor && python src/main.py
cd ../vscode-extension && npm run package
code --install-extension database-schema-assistant-0.2.0.vsix
```

## Configuration

### Python Extractor

**config.json:**
```json
{
  "oracle": {
    "host": "localhost",
    "port": 1521,
    "service_name": "ORCLPDB1",
    "schema": "YOUR_SCHEMA"
  },
  "output": {
    "base_path": "../vscode-extension/schema-data"
  }
}
```

**.env:**
```
ORACLE_USER=your_username
ORACLE_PASSWORD=your_password
```

### VS Code Extension

No configuration needed - schema is bundled with the extension.

## Performance

### Python Extractor
- 100 objects: ~30 seconds
- 1000 objects: 3-5 minutes

### VS Code Extension
- Index build: < 2 seconds (1000 objects)
- Search: < 10ms
- Memory: ~10-20 MB (1000 objects)
- Extension size: < 2 MB

## Requirements

### Python Extractor
- Python 3.9+
- Oracle database access
- python-oracledb 3.4.2
- python-dotenv 1.0.0

### VS Code Extension
- VS Code 1.100.0+
- GitHub Copilot subscription
- Node.js 20+ (for building)

## Troubleshooting

### Python Extractor Issues

**Connection Error:**
```
Error: ORA-12154: TNS:could not resolve the connect identifier
```
→ Check `service_name` in config.json

**Permission Error:**
```
Error: ORA-31603: object not found in schema
```
→ Grant SELECT ANY DICTIONARY and EXECUTE ON DBMS_METADATA

### VS Code Extension Issues

**@database not appearing:**
- Verify VS Code version >= 1.100.0
- Ensure GitHub Copilot is active
- Reload VS Code window

**Empty schema index:**
- Check that schema-data/ contains .sql files
- Run `Database: Refresh Schema Index` command

## Development

### Testing Python Extractor

```bash
# Dry run
python src/main.py --dry-run

# Extract specific categories
python src/main.py --skip-categories indexes triggers

# Debug mode
python src/main.py --log-level DEBUG
```

### Testing VS Code Extension

```bash
# Watch mode
npm run watch

# Debug in Extension Development Host
# Press F5 in VS Code
```

## Limitations

- **Oracle Only**: Currently supports Oracle databases only
- **Manual Updates**: Schema updates require re-running extractor
- **No Real-Time**: Schema is static, not connected to live database
- **Read-Only**: Cannot execute queries or modify database
- **Token Limits**: Very large schemas may exceed LLM context limits

## Future Enhancements

- [ ] Support for PostgreSQL, MySQL, SQL Server
- [ ] Dynamic schema loading from workspace
- [ ] Real-time schema synchronization
- [ ] Query execution with results display
- [ ] Schema comparison and diff tools
- [ ] Dependency graph visualization
- [ ] Multiple schema support
- [ ] Schema versioning and history

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.

## License

MIT

## Authors

Built with ❤️ for developers who want smarter database assistance.
