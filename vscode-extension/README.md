# Database Schema Assistant

A Copilot-aware VS Code extension that brings your Oracle database schema into GitHub Copilot Chat. Ask questions, generate SQL, and explore your database structure using natural language.

## Features

- 💬 **@database Chat Participant** - Talk to your schema in GitHub Copilot Chat
- 🔍 **Smart Search** - Find tables, views, procedures, and more by name or pattern
- 📖 **Explain Objects** - Get detailed explanations of database objects
- ⚡ **Generate SQL** - Create queries based on your schema structure
- 🚀 **Fast Index** - In-memory schema index for instant responses
- 📦 **Self-Contained** - All schema data bundled with the extension

## Requirements

- VS Code 1.100.0 or later
- GitHub Copilot subscription
- Pre-extracted Oracle schema DDL files (see python-extractor)

## Installation

### From .vsix File

```bash
code --install-extension database-schema-assistant-0.1.0.vsix
```

### From Source

```bash
cd vscode-extension
npm install
npm run bundle
npm run package
code --install-extension database-schema-assistant-0.1.0.vsix
```

## Usage

### Basic Chat

Open GitHub Copilot Chat and type `@database` followed by your question:

```
@database show me all tables
@database what columns are in the EMPLOYEES table?
@database how do I join EMPLOYEES and DEPARTMENTS?
```

### Commands

The extension provides three specialized commands:

#### `/find` - Search for Objects

```
@database /find employee
@database /find customer_order
```

Returns a list of matching tables, views, procedures, etc.

#### `/explain` - Explain an Object

```
@database /explain EMPLOYEES
@database /explain UPDATE_SALARY
```

Provides a detailed explanation of the object's structure and purpose.

#### `/generate` - Generate SQL

```
@database /generate query to find all employees in department 10
@database /generate procedure to update salary
```

Generates SQL code based on your schema.

### Examples

**List all tables:**
```
@database show me all the tables in the schema
```

**Understand a table:**
```
@database /explain EMPLOYEES
```

**Generate a query:**
```
@database /generate SELECT query to find employees hired in 2025
```

**Find specific objects:**
```
@database /find customer
```

**Ask about relationships:**
```
@database how are EMPLOYEES and DEPARTMENTS related?
```

## How It Works

1. **Schema Extraction** - The Python extractor connects to your Oracle database and extracts DDL for all objects
2. **Bundling** - DDL files are included in the extension package
3. **Indexing** - On activation, the extension builds an in-memory search index
4. **Context Awareness** - When you ask questions, relevant schema objects are provided to Copilot
5. **Smart Responses** - Copilot uses the schema context to give accurate, schema-specific answers

## Extension Settings

Currently, the extension works out-of-the-box with no configuration needed. Schema data is bundled with the extension.

## Commands

- `Database: Refresh Schema Index` - Rebuild the schema index (useful after updating schema files)

## Performance

- Index build time: < 2 seconds for 1000 objects
- Search queries: < 10ms
- Memory usage: ~10-20 MB for 1000 objects

## Updating Schema

To update the schema when your database changes:

1. Run the Python extractor to regenerate DDL files
2. Rebuild and repackage the extension
3. Reinstall the new .vsix file

```bash
# In python-extractor/
python src/main.py

# In vscode-extension/
npm run bundle
npm run package
code --install-extension database-schema-assistant-0.2.0.vsix
```

## Troubleshooting

### Extension Not Activating

Check the VS Code output panel (View → Output → Database Schema Assistant) for error messages.

### @database Not Appearing in Chat

- Ensure GitHub Copilot is installed and active
- Check that you're using VS Code 1.100.0 or later
- Try reloading VS Code (Command Palette → Reload Window)

### Schema Index Empty

- Verify that `schema-data/` folder contains .sql files
- Check extension logs for file reading errors
- Try running the refresh command: `Database: Refresh Schema Index`

### Slow Responses

- Large schemas (1000+ objects) may take longer to process
- Consider extracting only essential object types
- Check your internet connection (Copilot requires network access)

## Development

### Project Structure

```
vscode-extension/
├── src/
│   ├── extension.ts           # Extension entry point
│   ├── chatHandler.ts         # Chat request handler
│   ├── schemaIndex/
│   │   ├── schemaIndex.ts     # Index data structure
│   │   └── indexBuilder.ts    # DDL file parser
│   └── contextProviders/
│       └── tokenBudgetManager.ts  # Token budget management
├── schema-data/               # Bundled DDL files
├── package.json
└── tsconfig.json
```

### Building

```bash
npm install
npm run compile    # Compile TypeScript
npm run watch      # Watch mode for development
npm run bundle     # Bundle for production
npm run package    # Create .vsix
```

### Debugging

1. Open the project in VS Code
2. Press F5 to launch Extension Development Host
3. Open GitHub Copilot Chat in the development window
4. Use `@database` to test

## Architecture

The extension uses:
- **Chat Participant API** - Native VS Code integration with Copilot
- **In-Memory Index** - Fast search with inverted index
- **Token Budget Management** - Fits relevant schema within LLM context limits
- **Lazy Loading** - Index builds asynchronously on first use

## Limitations

- **Oracle Only** - Currently supports Oracle databases only
- **Static Schema** - Schema is bundled and doesn't update in real-time
- **No Query Execution** - Extension doesn't connect to databases or run queries
- **Read-Only** - Cannot modify database objects

## Future Enhancements

- Support for other databases (PostgreSQL, MySQL, SQL Server)
- Dynamic schema loading from workspace folders
- Multiple schema support
- Dependency visualization
- Schema comparison tools
- Query execution with results display

## License

MIT

## Support

For issues and feature requests, please file an issue on GitHub.
