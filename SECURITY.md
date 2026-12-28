# Security Policy

## Supported Versions

Only the latest minor release line of `flask-cors` receives security fixes.

| Version | Supported |
| ------- | --------- |
| 6.x     | Yes       |
| < 6.0   | No        |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, please use [GitHub Private Vulnerability Reporting](https://github.com/corydolphin/flask-cors/security/advisories/new) on this repository. This opens a private advisory visible only to maintainers and lets us coordinate a fix and CVE assignment before public disclosure.

### What to Include

To help triage the report quickly, please include:

- The affected `flask-cors` version (and Python / Flask versions)
- A minimal reproducible example or test case
- Expected vs. actual behavior (including exact request/response headers)
- An assessment of security impact and required configuration (e.g., whether `supports_credentials=True` or specific `origins`/`resources` settings are needed)

## Disclosure Process

`flask-cors` is a volunteer-maintained open-source project. Maintainers will review reports on a best-effort basis, confirm reproducibility, prepare a fix, and coordinate disclosure and release timing with the reporter.
