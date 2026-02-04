/**
 * Schema index data structure for fast lookups and search.
 */

export type ObjectType =
    | 'TABLE'
    | 'VIEW'
    | 'PROCEDURE'
    | 'FUNCTION'
    | 'PACKAGE'
    | 'PACKAGE_BODY'
    | 'INDEX'
    | 'TRIGGER';

export interface ColumnInfo {
    name: string;
    dataType: string;
    nullable: boolean;
}

export interface ParamInfo {
    name: string;
    dataType: string;
    mode: 'IN' | 'OUT' | 'IN OUT';
}

export interface SchemaObject {
    name: string;
    type: ObjectType;
    category: string;
    filePath: string;
    content: string;
    summary: string;
    dependencies: string[];
    columns?: ColumnInfo[];
    parameters?: ParamInfo[];
}

export class SchemaIndex {
    private objects: Map<string, SchemaObject>;
    private byType: Map<ObjectType, SchemaObject[]>;
    private byCategory: Map<string, SchemaObject[]>;
    private searchIndex: Map<string, Set<string>>;

    constructor() {
        this.objects = new Map();
        this.byType = new Map();
        this.byCategory = new Map();
        this.searchIndex = new Map();
    }

    /**
     * Add an object to the index.
     */
    addObject(obj: SchemaObject): void {
        this.objects.set(obj.name.toUpperCase(), obj);

        // Index by type
        if (!this.byType.has(obj.type)) {
            this.byType.set(obj.type, []);
        }
        this.byType.get(obj.type)!.push(obj);

        // Index by category
        if (!this.byCategory.has(obj.category)) {
            this.byCategory.set(obj.category, []);
        }
        this.byCategory.get(obj.category)!.push(obj);

        // Build search index
        this.indexForSearch(obj);
    }

    /**
     * Build inverted index for full-text search.
     */
    private indexForSearch(obj: SchemaObject): void {
        // Tokenize name and summary
        const tokens = [
            ...obj.name.toLowerCase().split('_'),
            ...this.tokenize(obj.summary)
        ];

        // Add columns to search index
        if (obj.columns) {
            obj.columns.forEach(col => {
                tokens.push(...col.name.toLowerCase().split('_'));
            });
        }

        tokens.forEach(token => {
            if (!this.searchIndex.has(token)) {
                this.searchIndex.set(token, new Set());
            }
            this.searchIndex.get(token)!.add(obj.name);
        });
    }

    /**
     * Tokenize text for search indexing.
     */
    private tokenize(text: string): string[] {
        return text
            .toLowerCase()
            .split(/\W+/)
            .filter(t => t.length > 2);
    }

    /**
     * Search for objects matching the query.
     */
    search(query: string): SchemaObject[] {
        const tokens = query.toLowerCase().split(/\s+/);
        const matchingSets = tokens.map(token =>
            this.searchIndex.get(token) || new Set()
        );

        if (matchingSets.length === 0) {
            return [];
        }

        // Intersection of all matching sets
        const intersection = matchingSets.reduce((acc, set) => {
            return new Set([...acc].filter(x => set.has(x)));
        });

        return Array.from(intersection)
            .map(name => this.objects.get(name)!)
            .filter(obj => obj !== undefined);
    }

    /**
     * Find object by exact name.
     */
    findByName(name: string): SchemaObject | undefined {
        return this.objects.get(name.toUpperCase());
    }

    /**
     * Find all objects of a specific type.
     */
    findByType(type: ObjectType): SchemaObject[] {
        return this.byType.get(type) || [];
    }

    /**
     * Find all objects in a category.
     */
    findByCategory(category: string): SchemaObject[] {
        return this.byCategory.get(category) || [];
    }

    /**
     * Get all objects.
     */
    getAll(): SchemaObject[] {
        return Array.from(this.objects.values());
    }

    /**
     * Get statistics about the index.
     */
    getStats(): { total: number; byType: Record<string, number> } {
        const byType: Record<string, number> = {};

        this.byType.forEach((objs, type) => {
            byType[type] = objs.length;
        });

        return {
            total: this.objects.size,
            byType
        };
    }

    /**
     * Clear the entire index.
     */
    clear(): void {
        this.objects.clear();
        this.byType.clear();
        this.byCategory.clear();
        this.searchIndex.clear();
    }
}
