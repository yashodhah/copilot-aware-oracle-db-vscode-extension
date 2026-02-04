/**
 * Builds schema index from DDL files.
 */

import * as vscode from 'vscode';
import * as fs from 'fs/promises';
import * as path from 'path';
import { SchemaIndex, SchemaObject, ObjectType, ColumnInfo, ParamInfo } from './schemaIndex';

export class IndexBuilder {
    private extensionUri: vscode.Uri;
    private schemaDataPath: string;

    constructor(extensionUri: vscode.Uri) {
        this.extensionUri = extensionUri;
        this.schemaDataPath = path.join(extensionUri.fsPath, 'schema-data');
    }

    /**
     * Build index from all DDL files.
     */
    async buildIndex(): Promise<SchemaIndex> {
        const index = new SchemaIndex();
        const startTime = Date.now();

        const categories = [
            'tables',
            'views',
            'procedures',
            'functions',
            'packages',
            'indexes',
            'triggers'
        ];

        let totalFiles = 0;

        for (const category of categories) {
            const categoryPath = path.join(this.schemaDataPath, category);

            try {
                // Check if directory exists
                await fs.access(categoryPath);

                const files = await fs.readdir(categoryPath);

                for (const file of files) {
                    if (!file.endsWith('.sql')) {
                        continue;
                    }

                    const filePath = path.join(categoryPath, file);
                    const content = await fs.readFile(filePath, 'utf-8');

                    const obj = this.parseSchemaObject(file, category, content, filePath);
                    index.addObject(obj);
                    totalFiles++;
                }
            } catch (err) {
                console.warn(`Failed to read category ${category}:`, err);
            }
        }

        const duration = Date.now() - startTime;
        console.log(`Built schema index: ${totalFiles} objects in ${duration}ms`);

        return index;
    }

    /**
     * Parse a single DDL file into a SchemaObject.
     */
    private parseSchemaObject(
        filename: string,
        category: string,
        content: string,
        filePath: string
    ): SchemaObject {
        // Extract object name from filename (e.g., "EMPLOYEES.sql" -> "EMPLOYEES")
        const name = path.basename(filename, '.sql');

        // Map category to object type
        const type = this.categoryToType(category);

        // Extract summary (first 500 chars, skip header comments)
        const summary = this.extractSummary(content);

        // Parse dependencies (referenced tables/views)
        const dependencies = this.extractDependencies(content);

        // Parse columns for tables/views
        const columns = (type === 'TABLE' || type === 'VIEW')
            ? this.extractColumns(content)
            : undefined;

        // Parse parameters for procedures/functions
        const parameters = (type === 'PROCEDURE' || type === 'FUNCTION')
            ? this.extractParameters(content)
            : undefined;

        return {
            name,
            type,
            category,
            filePath: path.relative(this.extensionUri.fsPath, filePath),
            content,
            summary,
            dependencies,
            columns,
            parameters
        };
    }

    /**
     * Map category to ObjectType.
     */
    private categoryToType(category: string): ObjectType {
        const typeMap: Record<string, ObjectType> = {
            'tables': 'TABLE',
            'views': 'VIEW',
            'procedures': 'PROCEDURE',
            'functions': 'FUNCTION',
            'packages': 'PACKAGE',
            'indexes': 'INDEX',
            'triggers': 'TRIGGER'
        };

        return typeMap[category] || 'TABLE';
    }

    /**
     * Extract summary from DDL content.
     */
    private extractSummary(content: string): string {
        // Skip header comments
        const lines = content.split('\n');
        const codeLines = lines.filter(l => !l.trim().startsWith('--'));

        // Take first 10 lines or 500 chars
        const summary = codeLines
            .slice(0, 10)
            .join('\n')
            .substring(0, 500);

        return summary;
    }

    /**
     * Extract dependencies (referenced tables/views) from DDL.
     */
    private extractDependencies(content: string): string[] {
        const deps = new Set<string>();

        // Match patterns like "FROM table_name" or "JOIN table_name"
        const tablePattern = /\b(?:FROM|JOIN|INTO)\s+([A-Z_][A-Z0-9_]*)/gi;
        let match;

        while ((match = tablePattern.exec(content)) !== null) {
            deps.add(match[1].toUpperCase());
        }

        return Array.from(deps);
    }

    /**
     * Extract column information from CREATE TABLE/VIEW.
     */
    private extractColumns(content: string): ColumnInfo[] | undefined {
        const columns: ColumnInfo[] = [];

        // Simple regex to match column definitions
        // Format: column_name datatype [NOT NULL]
        const columnPattern = /^\s*([A-Z_][A-Z0-9_]*)\s+([A-Z0-9()]+)(?:\s+(NOT\s+NULL))?/gim;
        let match;

        while ((match = columnPattern.exec(content)) !== null) {
            columns.push({
                name: match[1],
                dataType: match[2],
                nullable: !match[3]
            });
        }

        return columns.length > 0 ? columns : undefined;
    }

    /**
     * Extract parameter information from procedures/functions.
     */
    private extractParameters(content: string): ParamInfo[] | undefined {
        const params: ParamInfo[] = [];

        // Match parameter definitions
        // Format: param_name IN/OUT/IN OUT datatype
        const paramPattern = /\b([A-Z_][A-Z0-9_]*)\s+(IN|OUT|IN\s+OUT)\s+([A-Z0-9()%]+)/gi;
        let match;

        while ((match = paramPattern.exec(content)) !== null) {
            params.push({
                name: match[1],
                mode: match[2].replace(/\s+/g, ' ') as 'IN' | 'OUT' | 'IN OUT',
                dataType: match[3]
            });
        }

        return params.length > 0 ? params : undefined;
    }
}
