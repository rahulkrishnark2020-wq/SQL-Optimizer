# SQL Optimizer Agent

Paste or upload SQL of any size and get an optimized version with an explanation. Large scripts are split at statement boundaries and optimized part by part. Runs on your own computer and uses Claude through the Anthropic API.

## Requirements

- Python 3.8 or newer (no extra packages)
- A modern browser
- An Anthropic API key (create one in the Anthropic Console; API usage is billed)

## Quick start

1. Download or clone this repo.
2. Copy `.env.example` to `.env` and set your key:
   ```
   ANTHROPIC_API_KEY=your-api-key-here
   ```
3. Start it:
   - Windows: double-click `start.bat`
   - macOS / Linux: `./start.sh` (or `python3 server.py`)
4. Your browser opens `http://127.0.0.1:8000`.

Optional `.env` settings: `ANTHROPIC_MODEL` (default `claude-sonnet-5-5`), `ANTHROPIC_MAX_TOKENS` (default `16000`), `PORT` (default `8000`).

## Using it

- Paste SQL or choose several `.sql` / `.txt` files (they are merged).
- Pick the dialect (Redshift, Snowflake, BigQuery, PostgreSQL, MySQL, SQL Server, Oracle, Spark SQL or ANSI), a priority (balanced, performance, readability or cost), the maximum part size, and optionally add context such as table sizes and sort/dist keys.
- Each part returns three separate sections: **Optimized SQL**, **Changes** and **Risks and checks**.
- Copy a part, copy everything, or download all optimized SQL as a `.sql` file under a name you choose.
- Always compare results with the original query before using optimized SQL in production.

## Privacy and security

- Your SQL is sent to the Anthropic API through the local server. Check that your company allows this before using real code.
- The server listens on `127.0.0.1` only. Your key stays in `.env` on your machine; `.env` is in `.gitignore`, so never commit it.

## Files

```
server.py          local server (standard library only) and API proxy
app/index.html     the application
app/local-shim.js  browser downloads and the bridge to the server
.env.example       template for your API key
start.bat / start.sh   launchers
```
