<!--
SPDX-License-Identifier: CC-BY-4.0
SPDX-FileCopyrightText: 2026 Carlos Ulisses Flores (Codex Hash Ltda.)
-->

# 7. Community-health files and a private conduct channel

- Status: accepted
- Date: 2026-12-22

## Context

The repository is public and cited. Readers, reviewers and contributors expect a contribution guide, a code of conduct and
issue forms that ask for what a maintainer needs. The repository has one maintainer and no service, and a personal
e-mail address in a public file would expose data without a need.

## Decision

1. `CODE_OF_CONDUCT.md` is the Contributor Covenant 2.1 (CC BY 4.0), official text, changed only where the text asks for a
   contact method. The official text exists in English, Portuguese (Brazil), Spanish and Italian. There is no official
   Hebrew text: the Hebrew edition is a translation of the English text, read by a second model, and the English text is
   the binding one. The four translations live in `docs/community/`.
2. A conduct report goes through the repository's private report form (the one `SECURITY.md` names), with "Conduct report"
   in the title. No e-mail address is published.
3. `CONTRIBUTING` exists in English and, in `docs/community/`, in the other four languages of the README. The English
   file is the reference when they differ.
4. The issue forms are the repository's own, or one correction form (where, what it says, what it should say, the source) where it had none; blank issues are off. The pull-request template lists this repository's own checks.
5. The repository has no hash seal; the package code is untouched.
6. `codeql.yml` and `scorecard.yml` are added, with actions pinned by commit; `CITATION.cff`, `codemeta.json` and `.zenodo.json` are new.


## Alternatives considered

- A published e-mail address as the contact method: rejected, it exposes personal data and adds nothing the private form lacks.
- Waiting for an official Hebrew text: rejected, the other four languages of the README would stay ahead of it indefinitely.
- Machine translation without a second reader: rejected, an instruction that says what must not be edited has to survive translation.

## Consequences

- The private form was built for vulnerabilities; the title convention is what routes a conduct report. With one maintainer
  there is no independent body to appeal to, and this file says so instead of promising one.
- The four translations have to follow the English files; a change to a `CONTRIBUTING` file updates them in the same pull request.
