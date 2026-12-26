# 🪟 Windows, Linux and macOS

GitHub runs the tests on Windows and Linux. macOS should behave like Linux, but nobody has tried it.

| | Windows (PowerShell) | Linux, macOS, Git Bash |
|---|---|---|
| Install uv | `winget install astral-sh.uv` | see [uv](https://docs.astral.sh/uv/getting-started/installation/) |
| Start | `uv run webhook-inspector serve` | the same |
| Setting | `$env:WI_DB_PATH = "C:\temp\hooks.db"` | `export WI_DB_PATH=/tmp/hooks.db` |
| Send a test | `curl.exe -d hello HOOK_URL` | `curl -d hello HOOK_URL` |

Two things to know on Windows:

- In older PowerShell versions, `curl` is another program with other options. `curl.exe` is the real one.
- **Copy as curl** writes a command for Bash. Paste it into Git Bash, not into PowerShell.
