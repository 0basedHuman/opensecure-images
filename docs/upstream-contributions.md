# Upstream contributions, 2026-12-16 UTC

No third-party submissions or accepted changes. Confirm current contribution terms, CLA, DCO and test requirements for each project before proposing changes. Upstream submission needs separate authorization.

## Coder discussion draft

Would an opt-in minimal workspace profile without passwordless sudo be useful for managed deployments? The December 14 Ubuntu example includes an administrative path. Our proposed contract retains the interactive shell, curl, Git, CA trust and persistent home while moving package installation to the build. We would first like to validate a portable agent SSH and restart test against a disposable control plane. Are there supported bootstrap or template workflows that require sudo?

The [upstream recipe](https://github.com/coder/images/blob/c7cd0c472cdb9cee13d1c812f0e0ca2bd0015fbe/images/minimal/ubuntu.Dockerfile) and [local probe](../tests/e2e/workspace.py) are starting points. The probe depends on project-specific names and needs live validation and adaptation before proposing a patch. Keep the distinction between an intentional upstream feature and a narrower downstream profile.

## Other leads

Check [Hummingbird onboarding](https://hummingbird-project.io/docs/contributing/adding-images/) before proposing a recipe. Confirm [Wolfi contribution routing](https://github.com/wolfi-dev/os/blob/main/CONTRIBUTING.md) before submitting package changes. No prequalified alternative is established. For inference projects, first reproduce a specific compatibility gap with licensed fixtures. Scanner counts alone do not justify a patch.
