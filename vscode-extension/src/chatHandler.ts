/**
 * Chat participant handler for database schema queries.
 */

import * as vscode from 'vscode';
import { SchemaIndex, SchemaObject } from './schemaIndex/schemaIndex';
import { TokenBudgetManager } from './contextProviders/tokenBudgetManager';

export class DatabaseChatHandler {
    private schemaIndex: SchemaIndex | undefined;
    private tokenBudgetManager: TokenBudgetManager;

    constructor(schemaIndex?: SchemaIndex) {
        this.schemaIndex = schemaIndex;
        this.tokenBudgetManager = new TokenBudgetManager();
    }

    /**
     * Set or update the schema index.
     */
    setSchemaIndex(index: SchemaIndex): void {
        this.schemaIndex = index;
    }

    /**
     * Check if handler is ready (index is loaded).
     */
    isReady(): boolean {
        return this.schemaIndex !== undefined;
    }

    /**
     * Handle chat request.
     */
    async handleRequest(
        request: vscode.ChatRequest,
        context: vscode.ChatContext,
        stream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
    ): Promise<void> {
        if (!this.schemaIndex) {
            stream.markdown('⏳ Loading schema index...');
            return;
        }

        // Route based on command or infer from prompt
        if (request.command === 'find') {
            await this.handleFindCommand(request, stream, token);
        } else if (request.command === 'explain') {
            await this.handleExplainCommand(request, stream, token);
        } else if (request.command === 'generate') {
            await this.handleGenerateCommand(request, stream, token);
        } else {
            await this.handleGeneralQuery(request, context, stream, token);
        }
    }

    /**
     * Handle /find command - search for database objects.
     */
    private async handleFindCommand(
        request: vscode.ChatRequest,
        stream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
    ): Promise<void> {
        const query = request.prompt;
        const results = this.schemaIndex!.search(query);

        if (results.length === 0) {
            stream.markdown(`No objects found matching "${query}"`);
            return;
        }

        stream.markdown(`Found **${results.length}** object(s):\n\n`);

        for (const obj of results.slice(0, 10)) {
            stream.markdown(`- **${obj.name}** (${obj.type})`);

            // Add column info for tables/views
            if (obj.columns && obj.columns.length > 0) {
                const cols = obj.columns.slice(0, 3).map(c => c.name).join(', ');
                stream.markdown(` - Columns: ${cols}...`);
            }

            stream.markdown('\n');
        }

        if (results.length > 10) {
            stream.markdown(`\n...and ${results.length - 10} more\n`);
        }
    }

    /**
     * Handle /explain command - explain a database object.
     */
    private async handleExplainCommand(
        request: vscode.ChatRequest,
        stream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
    ): Promise<void> {
        const objectName = this.extractObjectName(request.prompt);
        const obj = this.schemaIndex!.findByName(objectName);

        if (!obj) {
            stream.markdown(`Object "${objectName}" not found in schema.`);
            return;
        }

        // Prepare context with DDL
        const messages = [
            vscode.LanguageModelChatMessage.User(
                `You are a database expert. Explain the following ${obj.type}:\n\n${obj.content}\n\n` +
                `Provide a clear explanation of its purpose, structure, and any notable features.`
            )
        ];

        await this.streamLLMResponse(request.model, messages, stream, token);
    }

    /**
     * Handle /generate command - generate SQL based on schema.
     */
    private async handleGenerateCommand(
        request: vscode.ChatRequest,
        stream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
    ): Promise<void> {
        const relevantObjects = this.findRelevantObjects(request.prompt);

        if (relevantObjects.length === 0) {
            stream.markdown('Could not find relevant schema objects for this query.');
            return;
        }

        // Build context with relevant DDL
        const contextDDL = this.tokenBudgetManager.buildContextWithBudget(relevantObjects);

        const messages = [
            vscode.LanguageModelChatMessage.User(
                `You are a SQL expert. Using the following schema:\n\n${contextDDL}\n\n` +
                `Generate SQL for: ${request.prompt}`
            )
        ];

        await this.streamLLMResponse(request.model, messages, stream, token);
    }

    /**
     * Handle general query about schema.
     */
    private async handleGeneralQuery(
        request: vscode.ChatRequest,
        context: vscode.ChatContext,
        stream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
    ): Promise<void> {
        const systemPrompt = this.buildSystemPrompt();
        const relevantObjects = this.findRelevantObjects(request.prompt);
        const contextDDL = this.tokenBudgetManager.buildContextWithBudget(relevantObjects);

        const messages = [
            vscode.LanguageModelChatMessage.User(
                `${systemPrompt}\n\nSchema Context:\n${contextDDL}\n\nUser Question: ${request.prompt}`
            )
        ];

        await this.streamLLMResponse(request.model, messages, stream, token);
    }

    /**
     * Build system prompt with schema statistics.
     */
    private buildSystemPrompt(): string {
        const stats = this.schemaIndex!.getStats();
        return `You are a helpful Oracle database expert assistant. You have access to a schema with ${stats.total} objects. ` +
            `You can answer questions about the schema, explain database objects, generate SQL queries, and help users understand the database structure. ` +
            `Always provide accurate information based on the provided DDL.`;
    }

    /**
     * Find relevant objects for a query using search.
     */
    private findRelevantObjects(prompt: string): SchemaObject[] {
        // Search index for relevant objects
        const searchResults = this.schemaIndex!.search(prompt);

        // Limit to top 5 most relevant to stay within token budget
        return searchResults.slice(0, 5);
    }

    /**
     * Extract object name from prompt (e.g., "explain EMPLOYEES" -> "EMPLOYEES").
     */
    private extractObjectName(prompt: string): string {
        // Try to find uppercase identifier
        const match = prompt.match(/\b([A-Z_][A-Z0-9_]*)\b/);
        return match ? match[1] : prompt.trim().toUpperCase();
    }

    /**
     * Stream LLM response to chat.
     */
    private async streamLLMResponse(
        model: vscode.LanguageModelChat,
        messages: vscode.LanguageModelChatMessage[],
        stream: vscode.ChatResponseStream,
        token: vscode.CancellationToken
    ): Promise<void> {
        try {
            const response = await model.sendRequest(messages, {}, token);

            for await (const fragment of response.text) {
                stream.markdown(fragment);
            }
        } catch (err) {
            if (err instanceof vscode.LanguageModelError) {
                console.error('Language model error:', err.message, err.code);

                let errorMessage = 'An error occurred while processing your request.';

                // Provide user-friendly error messages
                if (err.message.includes('NotFound')) {
                    errorMessage = 'No language model available. Please ensure GitHub Copilot is installed and active.';
                } else if (err.message.includes('Blocked')) {
                    errorMessage = 'Request was blocked due to content policy.';
                } else if (err.message.includes('NoPermissions')) {
                    errorMessage = 'No permission to use language model. Please check your GitHub Copilot subscription.';
                } else if (err.message.includes('Offline')) {
                    errorMessage = 'Unable to reach language model service. Please check your internet connection.';
                }

                stream.markdown(errorMessage);
            } else {
                stream.markdown('An unexpected error occurred. Please try again.');
                console.error('Unexpected error:', err);
            }
        }
    }
}
