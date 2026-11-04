# external/ — vendor code (NOT ours)

Third-party repositories are cloned here by `scripts/setup.sh` at the exact
commits pinned in `PINNED_COMMITS.json`. They are git-ignored by this repo and
must never be edited in place. Our experiments either run them unmodified
(Phase 1) or import them read-only. Any adaptation lives under `src/`.
