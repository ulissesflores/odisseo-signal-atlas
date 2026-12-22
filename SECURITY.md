# Security Policy

## Secrets

- Keep `ODISSEO_X_BEARER_TOKEN` and `ODISSEO_GITHUB_TOKEN` only in local environment files.
- Never commit `.env`, `.env.local`, or production secrets.
- Rotate any token that is pasted into chat, terminals, or issue trackers.

## Public repository posture

- The project is intended to be public.
- Generated reports may be public, but credentials and private telemetry are never exported.
- All site links must point back to [Ulisses Flores](https://ulissesflores.com).

## Responsible changes

- Prefer environment examples over real credentials.
- Add tests for security-sensitive logic such as normalization, exclusion lists, and report output.


## Reporting a vulnerability

Report a vulnerability privately at
https://github.com/ulissesflores/odisseo-signal-atlas/security/advisories/new (the "Security" tab, "Report a
vulnerability"). Do not open a public issue for a security problem. Please include what you ran, what you expected and
what happened.

## Disclosure

You can expect an acknowledgement within 14 days and a decision on whether the report is in scope within 30 days. A
confirmed vulnerability is disclosed in a public security advisory once a fix is published, or after 90 days if no fix is
possible, crediting the reporter unless they ask otherwise.

## Supported versions

Only the latest commit on the main branch is maintained; there is no tagged release yet.
