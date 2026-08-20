# Security and curriculum data policy

## Scope

Polymath is a public website and public repository. The security goal is therefore **data minimization**, not pretending that public browser content can be made non-copyable.

## Threat model

Assume an attacker can:

- clone the repository and inspect every currently published file;
- download every static asset delivered to a browser;
- inspect JavaScript, network requests and browser storage;
- scrape public pages repeatedly and correlate visible information with other sources.

Do **not** assume that obfuscation, minification, WebAssembly, hidden routes, signed-but-public URLs, or JavaScript-side encryption can keep publicly rendered data secret. If the browser has the key and ciphertext, the browser user can recover the plaintext.

## Public data allowlist

`data/public/learning_graph.json` is intentionally lossy. Each node may contain only:

- `id`: a non-source stable hash identifier generated from the display title;
- `title`: the human-readable course title required by the UI;
- `area`: one coarse learning-domain label.

The graph may additionally contain only directed edges between those derived IDs. It must not contain course numbers, plan IDs, credits, hours, semester fields, course-group metadata, professional/major membership, source URLs, provenance keys, raw hierarchy trees, or source record blobs.

The public graph can still be scraped. Its reduced schema only lowers the amount and reusability of exposed metadata.

## Private / protected inputs

The following must stay outside the repository and outside GitHub Pages artifacts:

- raw NJU curriculum / training-plan JSON, spreadsheets or database exports;
- program-major-college hierarchy dumps;
- personal study-progress exports;
- private drafts or source notes that are not intentionally published;
- credentials, API tokens, browser storage state, cookies, or authentication material.

`.gitignore`, tests and `scripts/check_repo_safety.py` provide guardrails. They are not a substitute for reviewing `git diff --cached` before committing.

## Source-to-public transformation

`scripts/build_public_graph.py` accepts a legacy graph source only when the source path is outside the repository. It generates the strict allowlisted graph and drops every other field. The transformation is deterministic with respect to node titles and relationships.

Do not add the private source file to the repo merely to run the generator.

## When raw curriculum access is actually required

If a future feature truly needs raw plan data, keep the source in private server-side storage and return only the smallest response needed for an authenticated request. A minimal production design could use a Cloudflare Worker (or equivalent) in front of private KV/R2/D1 storage with:

- authenticated access for private views;
- response-field allowlists;
- request rate limiting and abuse controls;
- audit logging and the ability to revoke access;
- secrets stored in the platform secret manager, never committed to Git.

This protects the **private source boundary**. It still cannot prevent an authorized user from copying fields that are legitimately returned to that user's browser.

## Git history caveat

Before this migration, the repository tracked large curriculum exports and a personal progress JSON. A normal deletion commit removes them from the current tree but **does not erase old Git objects or already-fetched copies**. If those historical blobs were published and must be treated as confidential, the repository owner should separately perform a coordinated history purge (for example with `git filter-repo`), force-update the remote, invalidate caches where possible, and assume prior clones may still retain copies.

That history rewrite is deliberately not performed by the normal site build or by this feature branch because it is destructive and affects every collaborator.
