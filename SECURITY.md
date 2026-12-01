# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| Earlier internal releases | No |

## Report a Vulnerability

Do not open a public issue for a vulnerability.

Use GitHub private vulnerability reporting. Open the **Security** tab of the repository and select **Report a vulnerability**. Include these items:

- The affected version or commit.
- The steps to reproduce the problem.
- The impact that you see.

If the form is not available, open an issue titled "Security contact request". Do not put technical details in it. A maintainer then arranges a private channel.

We acknowledge each report and tell you the next step. We credit you in the fix if you want.

## Scope

In scope:

- The CLI and the engine in `engine/`, including the way they read untrusted files such as draw files and bet JSON files.
- The assisted dispatcher (`./p4lottery dispatch`).
- The API sidecar (`./p4lottery serve`) and the Go gateway in `gateway/`.
- The installers in `packaging/` and the release workflow.
- Personal data in the repository or in its Git history.

Out of scope:

- Prediction accuracy. A strategy that does not predict a draw is not a vulnerability.
- A vulnerability in a third-party dependency. Report it to the upstream project. Tell us if the version that we use is affected.
- An attack that needs access to your own user account on your machine.

## Security Notes for Users

- **Dispatcher.** The dispatcher opens a visible browser. You log in and you pay. It does not bypass credentials and it does not pay for you. The browser profile in `.scratch/browser_session` keeps your login session. Git ignores `.scratch/`. Never share or commit this folder. Screenshots in `.scratch/comprovantes/` can show your account name.
- **API sidecar.** `./p4lottery serve` listens on `127.0.0.1:8000` by default. The API has no authentication. Do not bind it to a public address.
- **Gateway.** The Go gateway listens on all network interfaces, on port `8080` by default (`PORT`). It forwards requests to `SIDECAR_URL` (default `http://127.0.0.1:8000`). Run it only on a trusted network or behind a firewall.
- **Installers.** `packaging/install.sh` and `packaging/install.ps1` check the SHA-256 of each download. Read a script before you pipe it into a shell.
- **Personal data.** Some strategies take a name or a birth date as input. Pass these values at run time or keep them in git-ignored files. Do not commit them. See the [PII Policy](docs/agents/pii-policy.md).
- **Dependencies.** Dependabot watches the dependencies. See `.github/dependabot.yml`.
