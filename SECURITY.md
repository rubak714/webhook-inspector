# 🔒 Security

Everything in a webhook was written by somebody else. This is how the inspector deals with that:

<table>
<tr><th width="180" align="left">Danger</th><th width="330" align="left">Protection</th><th width="330" align="left">Checked by</th></tr>
<tr><td>Code in a header, path or body runs in my browser</td><td>only <code>textContent</code>, and a Content Security Policy without inline scripts</td><td><a href="tests/test_page.py">test_page.py</a>, <a href="tests/test_security.py">test_security.py</a></td></tr>
<tr><td>A captured HTML page is opened on this address</td><td>bodies can only be downloaded, never displayed as a page</td><td>test_security.py</td></tr>
<tr><td>The copied curl command runs something in my shell</td><td>every value is quoted, control characters are encoded, <code>@file</code> is never read</td><td>test_security.py, with a real Bash</td></tr>
<tr><td>Somebody with the hook URL reads the requests of others</td><td>reading needs a second, unrelated ID</td><td>test_security.py</td></tr>
<tr><td>Strangers create inspectors on a public address</td><td>a password, if <code>WI_PASSWORD</code> is set</td><td>test_security.py</td></tr>
<tr><td>The secret ID appears in the server log</td><td>it is shortened there</td><td><a href="tests/test_cli.py">test_cli.py</a></td></tr>
<tr><td>A small body becomes huge while it is prepared for reading</td><td>limits for formatting, unpacking and form fields</td><td><a href="tests/test_bodies.py">test_bodies.py</a>, drill</td></tr>
<tr><td>Guessing a signature by measuring time</td><td>comparison in constant time</td><td><code>hmac.compare_digest</code></td></tr>
<tr><td>The server is used to attack other addresses</td><td>it never calls an address. Forwarding runs on my computer</td><td></td></tr>
</table>

Signing secrets are used once for the check and never stored. There are no passwords in this repository. The
secrets in the tests and in `scripts/` are invented or come from public documentation.

**What is missing:** user accounts, a rate limit and encryption of the file. So it belongs on my own computer or
behind a protected proxy. More in [known limits](docs/LIMITATIONS.md).

**Found something?** Please open an issue. If it should not be public, use "Report a vulnerability" in the
Security tab, if it is available there.
