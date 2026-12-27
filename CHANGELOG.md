# Changelog

## 0.3.0, 27 December 2026

- `WI_PASSWORD` protects who can create inspectors, for example while a tunnel is open
- The page is tested in a real browser on every push
- The badges are files in this repository and do not depend on another website
- Simpler README, and the same table width on every page

## 0.2.0, 26 December 2026

**New**

- Overview with four numbers and three charts
- Recognises eight senders and counts repeated deliveries
- Says why a signature does not match
- Shows form fields, files and compressed bodies
- Filter, arrow keys, and a counter in the title of a background tab
- Export of all requests as one file
- `webhook-inspector new`, Docker, demo webhooks, a drill and a detective game

**Repaired**

- A nested JSON body could grow 900 times in the formatted view
- The forward command could skip a request when the server crashed
- Prices such as `10.00` were shown as `10.0`
- The secret ID of an inspector appeared in the server log

Databases of version 0.1.0 are upgraded at the first start.

## 0.1.0, 25 December 2026

- First version: capture, live page, signature check, forwarding, custom replies, copy as curl
