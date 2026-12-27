# 🪟 Windows, Linux and macOS

GitHub runs the tests on Windows and Linux. macOS should behave like Linux, but nobody has tried it.

<table>
<tr><th width="180" align="left">What</th><th width="330" align="left">Windows (PowerShell)</th><th width="330" align="left">Linux, macOS, Git Bash</th></tr>
<tr><td>Install uv</td><td><code>winget install astral-sh.uv</code></td><td>see <a href="https://docs.astral.sh/uv/getting-started/installation/">uv</a></td></tr>
<tr><td>Start</td><td><code>uv run webhook-inspector serve</code></td><td>the same</td></tr>
<tr><td>Setting</td><td><code>$env:WI_DB_PATH = "C:\temp\hooks.db"</code></td><td><code>export WI_DB_PATH=/tmp/hooks.db</code></td></tr>
<tr><td>Send a test</td><td><code>curl.exe -d hello HOOK_URL</code></td><td><code>curl -d hello HOOK_URL</code></td></tr>
</table>

Two things to know on Windows:

- In older PowerShell versions, `curl` is another program with other options. `curl.exe` is the real one.
- **Copy as curl** writes a command for Bash. Paste it into Git Bash, not into PowerShell.
