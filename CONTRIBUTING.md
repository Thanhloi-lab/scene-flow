# Contributing to scene-flow

Thanks for helping. This guide covers local checks, commit messages, and pull requests.

## Ground rules

- Follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- Report security problems privately, as described in [SECURITY.md](SECURITY.md).
- Open an issue before a large change, so the approach can be agreed first.
- Do not edit the bundled third-party skills under `skills/` other than `skills/scene-flow/`. They ship unmodified from upstream. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Only add assets you have the right to redistribute, and record each one in `skills/scene-flow/assets/SOURCES.md`.

## Local checks

You need Node 22+, Python 3.10+, ffmpeg, and jq. Install the Python packages:

```bash
pip install pyyaml -r skills/scene-flow/requirements.txt
```

Run the same checks as CI from the repository root:

```bash
python3 tests/spec-check.py
python3 tests/agy-ide-install-test.py
bash tests/check-versions.sh
bash tests/check-bundled.sh
python3 tests/postiz-test.py
python3 tests/neon3d-build-test.py
node tests/glb-test.mjs
python3 tests/cleanui-build-test.py
python3 tests/stickman-build-test.py
python3 tests/clips-build-test.py
python3 tests/toon3d-build-test.py
claude plugin validate --strict .
bash tests/theme-fixture.sh /tmp/sf-check | tail -1
```

The last command must print `cd4a205e8157e3a4190910799ac8e515416f800075c393b75b16d356bd427d3b`. If your change intentionally alters the generated video, say so in the pull request and update the hash in `.github/workflows/ci.yml` and this file.

The toon3d fixture, `bash tests/theme-fixture.sh /tmp/sf-check-toon3d --theme toon3d | tail -1`, must print `5627e916eed968d001bd600c2611bd56ce8753aec3c5fb14a2b3187e6895233c`.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/). release-please builds the changelog and the next version from them.

| Type | Use for | Changelog |
|---|---|---|
| `feat` | a new capability | Features, minor bump |
| `fix` | a bug fix | Bug Fixes, patch bump |
| `docs` | documentation and skill reference text | Documentation |
| `perf` | a speed or size improvement | Performance |
| `refactor`, `test`, `ci`, `chore` | everything else | hidden |

Mark a breaking change with `!` after the type, for example `feat!: rename the neon3d theme`, or with a `BREAKING CHANGE:` footer.

Do not edit version numbers or `CHANGELOG.md` by hand. release-please updates them in its release pull request.

## Pull requests

1. Fork the repository and create a branch from `main`.
2. Make one focused change per pull request.
3. Run the local checks.
4. Fill in the pull request template.

Maintainers squash-merge pull requests, so the pull request title must also follow Conventional Commits.

## Releases

Releases run through [release-please](https://github.com/googleapis/release-please). Each push to `main` updates an open release pull request from the conventional commit messages. Merging that pull request updates `CHANGELOG.md` and the version in all five manifests, tags `vX.Y.Z`, and publishes the GitHub Release.

One-time setup by the owner:

- [ ] Audio redistribution rights verified by the owner.
- [ ] In repository Settings, Actions, General: allow GitHub Actions to create and approve pull requests.
- [ ] In repository Settings, Security: enable private vulnerability reporting.
- [ ] Protect `main` and require the `CI` checks.

Before merging a release pull request:

- [ ] CI does not run on release pull requests opened with the default `GITHUB_TOKEN`. Run the CI workflow on the release branch with **Run workflow**, or close and reopen the pull request.

## License

By contributing, you agree that your contributions are licensed under the [Apache License 2.0](LICENSE).
