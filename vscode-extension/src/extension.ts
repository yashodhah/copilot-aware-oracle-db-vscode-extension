/**
 * Database Schema Assistant VS Code Extension
 * Provides Copilot-aware chat participant for Oracle database schema.
 */

import * as vscode from 'vscode';
import { IndexBuilder } from './schemaIndex/indexBuilder';
import { SchemaIndex } from './schemaIndex/schemaIndex';
import { DatabaseChatHandler } from './chatHandler';

let schemaIndex: SchemaIndex | undefined;

/**
 * Extension activation.
 */
export async function activate(context: vscode.ExtensionContext) {
    console.log('Activating Database Schema Assistant extension...');

    // Create chat handler (initially without index)
    const handler = new DatabaseChatHandler();

    // Create chat participant
    const participant = vscode.chat.createChatParticipant(
        'database-schema.database',
        async (request, chatContext, stream, token) => {
            // Wait for index if not ready
            if (!handler.isReady() && schemaIndex) {
                handler.setSchemaIndex(schemaIndex);
            }

            return handler.handleRequest(request, chatContext, stream, token);
        }
    );

    // Set participant metadata
    participant.followupProvider = {
        provideFollowups: async (result, context, token) => {
            return [
                {
                    prompt: 'Show me all tables',
                    label: '📋 List all tables'
                },
                {
                    prompt: 'Generate a query',
                    label: '⚡ Generate SQL query'
                },
                {
                    prompt: 'Find procedures',
                    label: '🔍 Find procedures'
                }
            ];
        }
    };

    context.subscriptions.push(participant);

    // Build schema index asynchronously
    const indexPromise = buildSchemaIndex(context.extensionUri);

    indexPromise.then(index => {
        schemaIndex = index;
        handler.setSchemaIndex(index);

        const stats = index.getStats();
        vscode.window.showInformationMessage(
            `✓ Database schema loaded: ${stats.total} objects`
        );
    }).catch(error => {
        console.error('Failed to build schema index:', error);
        vscode.window.showErrorMessage(
            'Failed to load database schema. Check extension logs for details.'
        );
    });

    // Register refresh command
    context.subscriptions.push(
        vscode.commands.registerCommand('database-schema.refreshIndex', async () => {
            try {
                vscode.window.showInformationMessage('Refreshing schema index...');

                const newIndex = await buildSchemaIndex(context.extensionUri);
                schemaIndex = newIndex;
                handler.setSchemaIndex(newIndex);

                const stats = newIndex.getStats();
                vscode.window.showInformationMessage(
                    `✓ Schema index refreshed: ${stats.total} objects`
                );
            } catch (error) {
                console.error('Failed to refresh schema index:', error);
                vscode.window.showErrorMessage(
                    'Failed to refresh schema index. Check extension logs.'
                );
            }
        })
    );

    console.log('Database Schema Assistant extension activated');
}

/**
 * Build schema index from DDL files.
 */
async function buildSchemaIndex(extensionUri: vscode.Uri): Promise<SchemaIndex> {
    console.time('Schema index build');

    try {
        const indexBuilder = new IndexBuilder(extensionUri);
        const index = await indexBuilder.buildIndex();

        console.timeEnd('Schema index build');

        const stats = index.getStats();
        console.log('Schema index stats:', stats);

        return index;
    } catch (error) {
        console.timeEnd('Schema index build');
        throw error;
    }
}

/**
 * Extension deactivation.
 */
export function deactivate() {
    if (schemaIndex) {
        schemaIndex.clear();
        schemaIndex = undefined;
    }
}
