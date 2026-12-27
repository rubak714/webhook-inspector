# 🚧 Known limits

<table>
<tr><th width="180" align="left">Limit</th><th width="330" align="left">What it means</th><th width="330" align="left">What real use would need</th></tr>
<tr><td>No user accounts</td><td>one password for everybody who creates inspectors, and none at all if it is not set</td><td>a real login</td></tr>
<tr><td>No rate limit</td><td>whoever has a hook URL can send as much as they like</td><td>a limit in a proxy in front</td></tr>
<tr><td>One process</td><td>several workers would not hear about each other's requests</td><td>a message service such as Redis</td></tr>
<tr><td>A power cut</td><td>the last moments before it can be lost. A killed process loses nothing, that is tested</td><td><code>PRAGMA synchronous = FULL</code>, and it gets slower</td></tr>
<tr><td>Bodies above 1 MB</td><td>refused with 413 and not stored, not even in part</td><td>a higher <code>max_body_bytes</code> in <code>config.py</code></td></tr>
<tr><td>Only the newest 500 requests</td><td>a flood from a stranger pushes the interesting ones out</td><td>one inspector for each sender</td></tr>
<tr><td>Recognised senders</td><td>the headers can be faked. Only a valid signature is a proof</td><td></td></tr>
<tr><td>Retries</td><td>recognised for senders that repeat an ID in a known place</td><td>more entries in <code>services.py</code></td></tr>
<tr><td>Signatures</td><td>five kinds. Twilio and Discord are recognised, but not checked</td><td>their methods, one is not an HMAC at all</td></tr>
<tr><td>Forwarding</td><td>a failed request is not repeated by itself</td><td>a queue with waiting times</td></tr>
<tr><td>Data at rest</td><td>requests are not encrypted in the file</td><td>an encrypted disk, and no real customer data</td></tr>
</table>

**Not tried yet:** a real service on the internet, macOS, several weeks without a restart, and more than a few
open pages at the same time.
