/**
 * Token budget management for LLM context.
 */

import { SchemaObject } from '../schemaIndex/schemaIndex';

export class TokenBudgetManager {
    // Rough estimate: 1 token ≈ 4 characters
    private readonly CHARS_PER_TOKEN = 4;
    private readonly MAX_CONTEXT_TOKENS = 8000; // Reserve tokens for response

    /**
     * Select objects that fit within token budget.
     */
    selectObjectsForContext(
        objects: SchemaObject[],
        maxTokens: number = this.MAX_CONTEXT_TOKENS
    ): SchemaObject[] {
        const selected: SchemaObject[] = [];
        let currentTokens = 0;

        for (const obj of objects) {
            const objTokens = this.estimateTokens(obj.content);

            if (currentTokens + objTokens <= maxTokens) {
                // Include full content
                selected.push(obj);
                currentTokens += objTokens;
            } else {
                // Try to fit summary instead
                const summaryTokens = this.estimateTokens(obj.summary);
                if (currentTokens + summaryTokens <= maxTokens) {
                    // Create truncated version with summary
                    selected.push({
                        ...obj,
                        content: obj.summary + '\n...(truncated)'
                    });
                    currentTokens += summaryTokens;
                } else {
                    break; // Budget exhausted
                }
            }
        }

        return selected;
    }

    /**
     * Estimate token count for text.
     */
    private estimateTokens(text: string): number {
        return Math.ceil(text.length / this.CHARS_PER_TOKEN);
    }

    /**
     * Build context string with token budget enforcement.
     */
    buildContextWithBudget(
        objects: SchemaObject[],
        maxTokens: number = this.MAX_CONTEXT_TOKENS
    ): string {
        const selected = this.selectObjectsForContext(objects, maxTokens);

        return selected
            .map(obj => `-- ${obj.name} (${obj.type})\n${obj.content}`)
            .join('\n\n');
    }

    /**
     * Build minimal context with just object names and types.
     */
    buildMinimalContext(objects: SchemaObject[]): string {
        return objects
            .map(obj => {
                let info = `- ${obj.name} (${obj.type})`;

                // Add column info for tables/views
                if (obj.columns && obj.columns.length > 0) {
                    const cols = obj.columns
                        .slice(0, 5)
                        .map(c => c.name)
                        .join(', ');
                    info += `: ${cols}`;
                    if (obj.columns.length > 5) {
                        info += `, ...and ${obj.columns.length - 5} more`;
                    }
                }

                return info;
            })
            .join('\n');
    }

    /**
     * Get token budget stats for a set of objects.
     */
    getStats(objects: SchemaObject[]): {
        totalTokens: number;
        avgTokensPerObject: number;
        canFitInBudget: boolean;
    } {
        const totalTokens = objects.reduce(
            (sum, obj) => sum + this.estimateTokens(obj.content),
            0
        );

        return {
            totalTokens,
            avgTokensPerObject: objects.length > 0 ? totalTokens / objects.length : 0,
            canFitInBudget: totalTokens <= this.MAX_CONTEXT_TOKENS
        };
    }
}
