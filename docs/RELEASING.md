# Releasing

Six tag-triggered workflows in `.github/workflows/release-*.yml`. Nothing is
published until the owner does the one-time setup below and pushes a tag. Every
workflow re-runs that port's tests + conformance first and checks the tag
version equals the package version (where the package carries one; see Go/PHP).

## Versioning

Single source of truth per port: `docs/spec` is spec 1.0.0, independent of port
version. Ports are released independently, semver. Tag names:

| Port | Tag | Package version lives in |
|---|---|---|
| Python | `python-vX.Y.Z` | `packages/python/pyproject.toml` `[project].version` |
| JS | `js-vX.Y.Z` | `packages/js/package.json` `version` |
| Go | `go-vX.Y.Z` | no embedded version; tag IS version; workflow adds `packages/go/vX.Y.Z` |
| PHP | `php-vX.Y.Z` | no embedded version; workflow adds `vX.Y.Z`, read by Packagist |
| Java | `java-vX.Y.Z` | `packages/java/pom.xml` `<version>` |
| Rust | `rust-vX.Y.Z` | `packages/rust/Cargo.toml` `[package].version` |
| C# | `csharp-vX.Y.Z` | `packages/csharp/src/TrKit/TrKit.csproj` `<Version>` |
| Ruby | `ruby-vX.Y.Z` | `packages/ruby/lib/trkit/version.rb` `TrKit::VERSION` |

## One-time setup (owner, on the web)

### PyPI (`trkit-aea`, Trusted Publishing, no token)

1. pypi.org -> your account -> Publishing -> add pending publisher:
   - PyPI project name: `trkit-aea` (`trkit` belongs to another project; the import name stays `trkit`)
   - Owner/repository: `akiciemir/trkit`
   - Workflow name: `release-python.yml`
   - Environment: (leave blank)
2. No secret needed. `id-token: write` is already in the workflow.

### npm (`trkit-aea`, provenance)

1. Create the `@akiciemir` org (or own the `akiciemir` user scope).
2. Generate an npm automation token with publish rights.
3. Repo secret: `NPM_TOKEN`.
4. provenance requires `id-token: write` (already set) and a public repo.

### Go (module `github.com/akiciemir/trkit/packages/go`)

No setup. The module lives in `packages/go`; `release-go` tags the release
commit `packages/go/vX.Y.Z`, which is what `go get` resolves. The repository
must be public for the Go proxy to see it.

### PHP (Packagist `akiciemir/trkit`)

1. The repository root holds `composer.json`; its autoload points at
   `packages/php/src/`, so Packagist installs the repository as is.
2. `release-php` tags the release commit `vX.Y.Z` (Packagist only reads plain
   version tags). Plain `v*` tags on this repository therefore mean PHP versions.
3. After the repository is public: packagist.org -> Submit ->
   `https://github.com/akiciemir/trkit`, then connect the GitHub hook (or let
   Packagist poll).

### Maven Central (`io.github.akiciemir:trkit`, Sonatype Central Portal)

1. Register namespace `io.github.akiciemir` at central.sonatype.com.
   Verify ownership of GitHub user/org `akiciemir` (Central creates a verify
   repo to confirm, or TXT record for domains).
2. Create a Central Portal user token. Secrets: `CENTRAL_USERNAME`,
   `CENTRAL_PASSWORD`.
3. Create a GPG key (`gpg --full-generate-key`), publish the public key to a
   keyserver (`keyserver.ubuntu.com` / `keys.openpgp.org`). Secrets:
   `GPG_PRIVATE_KEY` (ASCII-armored `gpg --export-secret-keys --armor KEYID`),
   `GPG_PASSPHRASE`.
4. The `release` Maven profile in `packages/java/pom.xml` (source jar, javadoc
   jar, GPG sign, `central-publishing-maven-plugin`, server id `central`) is
   already wired; the workflow writes `~/.m2/settings.xml` from the secrets.

### crates.io (`trkit`)

1. Log in at crates.io with the GitHub account, verify the e-mail address.
2. Account Settings -> API Tokens -> New Token, scope `publish-new` and
   `publish-update` (optionally limited to the crate `trkit`).
3. Repo secret: `CARGO_REGISTRY_TOKEN`.

### NuGet (`TrKit`)

1. Log in at nuget.org with a Microsoft account, turn on 2FA.
2. Trusted Publishing -> add a policy: repository owner `akiciemir`, repository
   `trkit`, workflow file `release-csharp.yml`, no environment, scope `Push new
   packages and package versions`, glob pattern `TrKit`. No API key is stored.
3. Repo secret: `NUGET_USER` (the nuget.org user name, not the e-mail).

### RubyGems (`trkit`, Trusted Publishing, no token)

1. Log in at rubygems.org, turn on MFA.
2. Profile -> OIDC -> Pending trusted publishers -> create: gem name `trkit`,
   repository `akiciemir/trkit`, workflow file `release-ruby.yml`, no environment.
   After the first push it becomes a normal trusted publisher of the gem.
3. No secret needed. `id-token: write` is already in the workflow.

## Secret names (repo Settings -> Secrets and variables -> Actions)

| Secret | Used by | Purpose |
|---|---|---|
| `NPM_TOKEN` | release-js | npm publish token |
| `CENTRAL_USERNAME` | release-java | Sonatype Central Portal token name |
| `CENTRAL_PASSWORD` | release-java | Sonatype Central Portal token value |
| `GPG_PRIVATE_KEY` | release-java | ASCII-armored GPG private key |
| `GPG_PASSPHRASE` | release-java | GPG key passphrase |
| `CARGO_REGISTRY_TOKEN` | release-rust | crates.io publish token |
| `NUGET_USER` | release-csharp | nuget.org user name for Trusted Publishing (`NuGet/login`) |

## Tag commands

Bump the version first (see Versioning), commit, then:

```bash
git tag python-vX.Y.Z && git push origin python-vX.Y.Z
git tag js-vX.Y.Z && git push origin js-vX.Y.Z
git tag go-vX.Y.Z && git push origin go-vX.Y.Z
git tag php-vX.Y.Z && git push origin php-vX.Y.Z
git tag java-vX.Y.Z && git push origin java-vX.Y.Z
git tag rust-vX.Y.Z && git push origin rust-vX.Y.Z
git tag csharp-vX.Y.Z && git push origin csharp-vX.Y.Z
git tag ruby-vX.Y.Z && git push origin ruby-vX.Y.Z
```

The workflows check `tag == package version`, run tests + conformance, and only
then publish. They never publish on PRs or branches.
