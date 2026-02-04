# Quick Start Guide

Get your Oracle database schema into GitHub Copilot in 3 steps!

## Step 1: Extract Your Schema (5 minutes)

```bash
cd python-extractor

# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Configure database connection
cp config.json.example config.json
cp .env.example .env

# 3. Edit configuration files
# config.json - Set host, port, service_name, schema
# .env - Set ORACLE_USER and ORACLE_PASSWORD

# 4. Test connection (optional)
python src/main.py --dry-run

# 5. Extract schema
python src/main.py
```

**Expected Output:**
```
╔═══════════════════════════════════════════════════════════╗
║     Oracle Schema Extractor for VS Code Extension        ║
╚═══════════════════════════════════════════════════════════╝

✓ Database connection successful
✓ Extraction complete! Files written to: ../vscode-extension/schema-data
```

**Verify:**
```bash
ls -la ../vscode-extension/schema-data/tables/
# Should see .sql files for each table
```

## Step 2: Build the Extension (2 minutes)

```bash
cd ../vscode-extension

# 1. Install Node dependencies
npm install

# 2. Build and package
npm run bundle
npm run package

# 3. Verify .vsix created
ls -la *.vsix
```

**Expected Output:**
```
database-schema-assistant-0.1.0.vsix
```

## Step 3: Install and Use (1 minute)

```bash
# Install extension
code --install-extension database-schema-assistant-0.1.0.vsix
```

**In VS Code:**

1. Open GitHub Copilot Chat (Ctrl+Alt+I or Cmd+Option+I)
2. Type `@database` and press space
3. Ask questions about your schema!

**Try these:**
```
@database show me all tables
@database /find employee
@database /explain EMPLOYEES
@database /generate query to find records from last month
```

## Verification Checklist

- [ ] Python extractor runs without errors
- [ ] DDL files exist in `vscode-extension/schema-data/`
- [ ] .vsix file created successfully
- [ ] Extension installed in VS Code
- [ ] `@database` appears in Copilot Chat
- [ ] Extension shows "Database schema loaded: X objects" notification

## Common Issues

### Python Extractor

**"Configuration file not found"**
```bash
cp config.json.example config.json
```

**"Oracle credentials not found"**
```bash
cp .env.example .env
# Edit .env with your credentials
```

**"ORA-12154: TNS:could not resolve"**
- Check `service_name` in config.json
- Verify Oracle connection parameters

### VS Code Extension

**"@database not appearing"**
- Ensure VS Code version >= 1.100.0
- Verify GitHub Copilot is active
- Reload window: Cmd/Ctrl+Shift+P → "Reload Window"

**"Schema index empty"**
- Check that schema-data/ contains .sql files
- Run command: "Database: Refresh Schema Index"

## Next Steps

### Update Schema

When your database changes:

```bash
# Re-extract
cd python-extractor
python src/main.py

# Rebuild extension
cd ../vscode-extension
npm run package

# Reinstall
code --install-extension database-schema-assistant-0.2.0.vsix
```

### Advanced Usage

- Skip object types: `python src/main.py --skip-categories indexes triggers`
- Custom output: `python src/main.py --output /path/to/output`
- Debug mode: `python src/main.py --log-level DEBUG`

## Example Session

```
User: @database show me all tables

Copilot: Your schema contains the following tables:
- EMPLOYEES: Employee records
- DEPARTMENTS: Department information
- PROJECTS: Project tracking
- CUSTOMERS: Customer data
- ORDERS: Order history
...

User: @database /explain EMPLOYEES

Copilot: The EMPLOYEES table stores employee information with the following structure:

Columns:
- EMPLOYEE_ID (NUMBER): Primary key, unique employee identifier
- FIRST_NAME (VARCHAR2): Employee's first name
- LAST_NAME (VARCHAR2): Employee's last name
- EMAIL (VARCHAR2): Employee email address
- HIRE_DATE (DATE): Date employee was hired
- DEPARTMENT_ID (NUMBER): Foreign key to DEPARTMENTS table
...

User: @database /generate query to find employees hired in 2025

Copilot: Here's a SQL query to find employees hired in 2025:

SELECT
    employee_id,
    first_name,
    last_name,
    email,
    hire_date
FROM EMPLOYEES
WHERE hire_date >= TO_DATE('2025-01-01', 'YYYY-MM-DD')
  AND hire_date < TO_DATE('2026-01-01', 'YYYY-MM-DD')
ORDER BY hire_date DESC;
```

## Support

- Check logs: `python-extractor/logs/extraction_*.log`
- VS Code output: View → Output → "Database Schema Assistant"
- GitHub issues: [Report a problem]

## Success!

You now have a schema-aware GitHub Copilot! 🎉

Try asking complex questions like:
- "How do I join these three tables?"
- "What indexes exist on EMPLOYEES?"
- "Generate a stored procedure to..."
- "Explain the relationship between X and Y"

The more you use it, the more helpful it becomes!
