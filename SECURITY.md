# Security policy

## Supported versions

Security fixes are made to the latest release on PyPI.

## Reporting a vulnerability

Please **do not** open a public issue for security problems.

Report privately through GitHub's
[private vulnerability reporting](https://github.com/datarayx/naijastats/security/advisories/new),
or email **datarayx.insight@gmail.com** with "naijastats security" in the subject.

Include what you found, how to reproduce it, and the version affected. We aim to acknowledge reports
within 3 working days and will credit you in the fix unless you prefer otherwise.

## Scope

naijastats only reads public data over HTTPS and does not handle credentials. Relevant reports include,
for example, unsafe parsing of downloaded files, dependency vulnerabilities, or anything that could make
the package fetch from or write to an unintended location.
