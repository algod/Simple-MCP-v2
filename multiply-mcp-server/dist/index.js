#!/usr/bin/env node
import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { CallToolRequestSchema, ListToolsRequestSchema } from '@modelcontextprotocol/sdk/types.js';
import { promises as fs } from 'fs';
import { parse } from 'csv-parse/sync';
import { stringify } from 'csv-stringify/sync';
import path from 'path';
const server = new Server({
    name: 'multiply-csv-server',
    version: '1.0.0',
}, {
    capabilities: {
        tools: {},
    },
});
const multiplyCsvTool = {
    name: 'multiply_csv_numbers',
    description: 'Read a CSV file with numbers, multiply each by 10, and save to a new CSV file',
    inputSchema: {
        type: 'object',
        properties: {
            input_file: {
                type: 'string',
                description: 'Path to the input CSV file containing numbers',
            },
            output_file: {
                type: 'string',
                description: 'Path where the multiplied CSV file should be saved',
            },
        },
        required: ['input_file', 'output_file'],
    },
};
server.setRequestHandler(ListToolsRequestSchema, async () => {
    return {
        tools: [multiplyCsvTool],
    };
});
server.setRequestHandler(CallToolRequestSchema, async (request) => {
    if (request.params.name === 'multiply_csv_numbers') {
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
            // Extract and multiply numbers by 10
            const multipliedNumbers = [];
            const originalNumbers = [];
            for (const record of records) {
                const value = record[numberColumn];
                const num = parseFloat(value);
                if (!isNaN(num)) {
                    originalNumbers.push(num);
                    multipliedNumbers.push(num * 10);
                }
            }
            if (originalNumbers.length === 0) {
                throw new Error('No valid numbers found in the CSV file');
            }
            // Create output data with multiplied values
            const outputData = multipliedNumbers.map(num => ({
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
                        text: `Successfully multiplied ${originalNumbers.length} numbers by 10.\n` +
                            `Input file: ${args.input_file}\n` +
                            `Output file: ${args.output_file}\n` +
                            `Original values: ${originalNumbers.slice(0, 5).join(', ')}${originalNumbers.length > 5 ? '...' : ''}\n` +
                            `Multiplied values: ${multipliedNumbers.slice(0, 5).join(', ')}${multipliedNumbers.length > 5 ? '...' : ''}`,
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
    console.error('Multiply CSV MCP Server is running');
}
main().catch((error) => {
    console.error('Fatal error in main():', error);
    process.exit(1);
});
//# sourceMappingURL=index.js.map