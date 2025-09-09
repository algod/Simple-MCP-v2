#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { CallToolRequestSchema, ListToolsRequestSchema } from '@modelcontextprotocol/sdk/types.js';
import { promises as fs } from 'fs';
import { parse } from 'csv-parse/sync';
import { stringify } from 'csv-stringify/sync';
import path from 'path';
const server = new Server({
    name: 'sort-csv-server',
    version: '1.0.0',
}, {
    capabilities: {
        tools: {},
    },
});
const sortCsvTool = {
    name: 'sort_csv_numbers',
    description: 'Read a CSV file with numbers, sort them in descending order, and save to a new CSV file',
    inputSchema: {
        type: 'object',
        properties: {
            input_file: {
                type: 'string',
                description: 'Path to the input CSV file containing numbers',
            },
            output_file: {
                type: 'string',
                description: 'Path where the sorted CSV file should be saved',
            },
        },
        required: ['input_file', 'output_file'],
    },
};
server.setRequestHandler(ListToolsRequestSchema, async () => {
    return {
        tools: [sortCsvTool],
    };
});
server.setRequestHandler(CallToolRequestSchema, async (request) => {
    if (request.params.name === 'sort_csv_numbers') {
        const args = request.params.arguments;
        try {
            // Read the input CSV file
            const inputPath = path.resolve(args.input_file);
            const fileContent = await fs.readFile(inputPath, 'utf-8');
            // Parse CSV content
            const records = parse(fileContent, {
                columns: true,
                skip_empty_lines: true,
                trim: true,
            });
            // Extract the column name (assuming first column contains numbers)
            const columns = Object.keys(records[0] || {});
            if (columns.length === 0) {
                throw new Error('CSV file is empty or has no columns');
            }
            const numberColumn = columns[0]; // Use first column
            // Extract and convert numbers
            const numbers = [];
            for (const record of records) {
                const value = record[numberColumn];
                const num = parseFloat(value);
                if (!isNaN(num)) {
                    numbers.push(num);
                }
            }
            if (numbers.length === 0) {
                throw new Error('No valid numbers found in the CSV file');
            }
            // Sort numbers in descending order
            numbers.sort((a, b) => b - a);
            // Create output data
            const outputData = numbers.map(num => ({
                [numberColumn]: num.toString(),
            }));
            // Generate CSV string
            const csvOutput = stringify(outputData, {
                header: true,
                columns: [numberColumn],
            });
            // Write to output file
            const outputPath = path.resolve(args.output_file);
            await fs.writeFile(outputPath, csvOutput, 'utf-8');
            // Return success result
            const result = {
                content: [
                    {
                        type: 'text',
                        text: `Successfully sorted ${numbers.length} numbers in descending order.\n` +
                            `Input file: ${args.input_file}\n` +
                            `Output file: ${args.output_file}\n` +
                            `Sorted values: ${numbers.slice(0, 10).join(', ')}${numbers.length > 10 ? '...' : ''}`,
                    },
                ],
            };
            return result;
        }
        catch (error) {
            const errorMessage = error instanceof Error ? error.message : 'Unknown error occurred';
            const result = {
                content: [
                    {
                        type: 'text',
                        text: `Error processing CSV file: ${errorMessage}`,
                    },
                ],
                isError: true,
            };
            return result;
        }
    }
    // Tool not found
    return {
        content: [
            {
                type: 'text',
                text: `Unknown tool: ${request.params.name}`,
            },
        ],
        isError: true,
    };
});
async function main() {
    const transport = new StdioServerTransport();
    await server.connect(transport);
    console.error('Sort CSV MCP Server is running');
}
main().catch((error) => {
    console.error('Fatal error in main():', error);
    process.exit(1);
});
//# sourceMappingURL=index.js.map