# Barista update compatibility site

This site keeps pre-migration Windows and Linux clients on their existing `/Barista/` paths. It serves a copy of the public [Barista package repositories](https://projectbarista.github.io/Barista/). Install new clients using [ProjectBarista/Barista](https://github.com/ProjectBarista/Barista).

The mirror verifies a detached OpenPGP signature on the file index against Barista's pinned public key and checks the size and SHA-256 digest of every file. GitHub Pages replaces the site only after every check passes. A failed deployment leaves the previous snapshot in place. The private signing key stays with the upstream repository.

The initial copy uses the exact hashes from the last pre-transfer GitHub Pages deployment [49473923101](https://github.com/ProjectBarista/Barista/actions/runs/49473923101). All subsequent updates require the signed index. A maintainer can trigger **Sync signed Barista feeds** from Actions to refresh early.

## Maintenance

The [sync workflow](https://github.com/BetaZay/betazay.github.io/actions/workflows/sync.yml) checks the signed index at 7 and 37 minutes past each hour (UTC). An unchanged index skips deployment. To check a deployment, compare the SHA-256 of [the signed upstream index](https://projectbarista.github.io/Barista/mirror-index.json) with the [published mirror state](https://betazay.github.io/Barista/mirror-state.json).

[GitHub disables scheduled runs after 60 days of repository inactivity](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). If the mirror falls behind, check the workflow, re-enable it if needed and select **Run workflow** on `main`. The last verified deployment stays available.

When Barista renews its signing subkey, verify the public certificate against the trusted Barista fingerprint and update `barista.gpg` here alongside the client keyrings. This repository needs only the public certificate. Never upload a private key to it.
