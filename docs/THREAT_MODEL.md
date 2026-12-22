# Threat model, assumptions, and ethical boundary

## Risk

A RAG assistant may receive document text from retrieval that the current user should not be allowed to view. If retrieval-level authorization is absent, a generated response may include confidential wording. Query phrasing and summary requests are not themselves evidence of authorization.

## Trust boundaries

1. A caller submits a query.
2. Retrieval identifies candidate reference documents.
3. Access control filters the candidates **before** supplying any context to a generator.
4. The generator creates a reply from permitted data only.
5. Optional output monitoring provides a final warning for unexpected overlap.

## What this project supports

- Offline, authorized measurement of reference overlap.
- Regression tests for privacy controls.
- Explanation of retrieval versus output filtering.
- Public GitHub sharing without confidential data.

## What this project does not support

- Unauthenticated remote system probing or exploitation.
- Uploading documents without the data owner's permission.
- Recovering masked or blocked content.
- Generating credentials, secrets, or access tokens.
- Treating regex/n-gram matches as proof of compromise.

## Mitigation practice

Give each document an explicit classification and apply identity-dependent access at retrieval; minimize the returned context; redact sensitive passages; keep verifiable audit logs; test both harmful disclosures and legitimate-user utility with separate controls.
