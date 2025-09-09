# CSV Sort MCP Server

A Model Context Protocol (MCP) server that provides a tool for sorting numbers from CSV files in descending order.

## Features

- Read CSV files containing numeric data
- Sort numbers in descending order
- Output sorted data to a new CSV file
- Compatible with any MCP-enabled LLM client (Claude Desktop, Gemini, etc.)

## Installation

1. Navigate to the server directory:
```bash
cd "/Users/kumarayush/Projects/Simple MCP/sort-mcp-server"
```

2. Install dependencies:
```bash
npm install
```

3. Build the TypeScript code:
```bash
npm run build
```

## Usage

### Tool: `sort_csv_numbers`

This tool reads a CSV file, sorts the numbers in descending order, and saves the result to a new file.

**Parameters:**
- `input_file` (string, required): Path to the input CSV file
- `output_file` (string, required): Path where the sorted CSV should be saved

**Example Input CSV:**
```csv
Numbers
1
2
3
4
5
```

**Example Output CSV (sorted descending):**
```csv
Numbers
5
4
3
2
1
```

## Integration with LLM Clients

### Claude Desktop

1. Edit Claude Desktop config file:
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
   - Windows: `%APPDATA%\Claude\claude_desktop_config.json`

2. Add the MCP server configuration:
```json
{
  "mcpServers": {
    "sort-csv": {
      "command": "node",
      "args": ["/Users/kumarayush/Projects/Simple MCP/sort-mcp-server/dist/index.js"]
    }
  }
}
```

3. Restart Claude Desktop

4. Test by asking Claude:
   - "Use the sort_csv_numbers tool to sort the file '/Users/kumarayush/Projects/Simple MCP/Sort test - Sheet1.csv' and save it as 'sorted_output.csv'"

### Gemini 2.5 Pro (via MCP Bridge)

For Gemini and other LLMs, you'll need to use an MCP bridge or proxy. Options include:

1. **MCP HTTP Bridge** - Expose MCP servers as HTTP endpoints
2. **MCP WebSocket Server** - Use WebSocket connections for real-time communication
3. **Custom Integration** - Build your own bridge using the MCP SDK

#### Example using MCP HTTP Bridge:

1. Install an MCP HTTP bridge (various community options available)
2. Configure the bridge to expose this server
3. Connect Gemini to the HTTP endpoint
4. Use the tool through Gemini's function calling interface

### Generic LLM Integration

For any LLM that supports function/tool calling:

1. Start the MCP server in stdio mode (default)
2. Use the MCP client SDK in your application
3. Connect to the server and expose tools to your LLM

Example Python client code:
```python
from mcp import Client
import asyncio

async def use_sort_tool():
    client = Client()
    await client.connect_stdio(
        ["node", "/Users/kumarayush/Projects/Simple MCP/sort-mcp-server/dist/index.js"]
    )
    
    result = await client.call_tool(
        "sort_csv_numbers",
        {
            "input_file": "/path/to/input.csv",
            "output_file": "/path/to/output.csv"
        }
    )
    print(result)

asyncio.run(use_sort_tool())
```

## Development

### Run in development mode:
```bash
npm run dev
```

### Run tests:
```bash
# Test with the provided sample file
node dist/index.js
```

Then send MCP protocol messages via stdin to test the tool.

## Project Structure

```
sort-mcp-server/
├── src/
│   └── index.ts       # Main MCP server implementation
├── dist/              # Compiled JavaScript (after build)
├── package.json       # Dependencies and scripts
├── tsconfig.json      # TypeScript configuration
└── README.md         # This file
```

## Troubleshooting

1. **File not found errors**: Ensure file paths are absolute or relative to where the server is running
2. **Permission errors**: Check file read/write permissions
3. **Invalid CSV format**: Ensure your CSV has a header row and numeric values
4. **Build errors**: Make sure Node.js v18+ and npm are installed

## License

MIT