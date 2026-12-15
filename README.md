# Barista update compatibility site

This site keeps pre-migration Windows and Linux clients on their existing `/Barista/` paths. It serves a copy of the public [Barista package repositories](https://projectbarista.github.io/Barista/). Install new clients using [ProjectBarista/Barista](https://github.com/ProjectBarista/Barista).

The mirror verifies a detached OpenPGP signature on the file index against Barista's pinned public key and checks the size and SHA-256 digest of every file. GitHub Pages replaces the site only after every check passes. A failed deployment leaves the previous snapshot in place. The private signing key stays with the upstream repository.

The initial copy uses the exact hashes from the last pre-transfer GitHub Pages deployment [49473923101](https://github.com/ProjectBarista/Barista/actions/runs/49473923101). All subsequent updates require the signed index. A maintainer can trigger **Sync signed Barista feeds** from Actions to refresh early.
