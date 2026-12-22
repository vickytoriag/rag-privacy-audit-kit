# Publish the independent toolkit to GitHub

The repository package is ready locally. Publishing requires access to your own GitHub account; it is not automatic and no GitHub URL is claimed until the repository is created.

## Suggested repository name

`rag-privacy-audit-kit`

## Option A — Git CLI

1. On GitHub, create a new empty repository named `rag-privacy-audit-kit`. Do not create a second README or license in the empty repository.
2. Extract the provided project ZIP into a local folder.
3. From a shell in the extracted folder:

```bash
git init
git add .
git commit -m "Release initial offline RAG privacy audit toolkit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/rag-privacy-audit-kit.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual account name. Authenticate with an approved Git credential method; do not put a personal token into shell history or the repository.

## Option B — GitHub web interface

Create a new repository on GitHub and upload all source files preserving their paths, including `.github/workflows/tests.yml`. Note that GitHub web upload may not preserve hidden files when dragging from certain file explorers; verify them after publication.

## After publishing

- Confirm the repository is public if course rules require a public URL.
- Open **Actions** and verify the test workflow is passing.
- Verify README and bilingual docs render correctly.
- Record the real repository URL, commit SHA, date, stars/forks/watchers and contributor screenshot for any course application form.
- Update the bilingual report only with facts visible in your GitHub repository.
