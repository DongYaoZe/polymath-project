# Production deployment

## Recommended path: GitHub Pages + Actions

The public Polymath site is fully static after build, so GitHub Pages is the simplest production path. No private curriculum source and no secret are required at runtime.

The workflow in `.github/workflows/pages.yml`:

1. checks out the repository;
2. sets up Python;
3. runs unit tests and the repository safety guard;
4. builds `dist/`;
5. uploads only `dist/` as the Pages artifact;
6. deploys it with GitHub's OIDC-backed Pages action.

### One-time repository setting

In GitHub repository **Settings → Pages → Build and deployment**, choose **GitHub Actions** as the source. After this is enabled, a push to `main` triggers the production deploy. For a project repository named `polymath-project`, the normal Pages URL is under the owner's `github.io/polymath-project/` path unless a custom domain is configured later.

## Local production-equivalent check

```powershell
python -m unittest discover -s tests -v
python scripts/check_repo_safety.py
python scripts/build_site.py
python -m http.server 8000 -d dist
```

All site references are relative, so the same artifact works at localhost and under a GitHub Pages project subpath.

## Why no backend is required now

The current production artifact contains only information intentionally approved for public display. Introducing a Worker merely to hide a key in front of the same public data would add complexity without protecting browser-visible content.

If a future feature requires raw private plan records, add a server-side protected API as described in `SECURITY.md`; do not put the raw source or its decryption key into the static Pages artifact.
