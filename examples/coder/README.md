# Disposable Coder workspace probe

This Docker template is a QA example for one isolated **Linux amd64** host. The path `ghcr.io/0basedhuman/opensecure-images/coder-workspace` is proposed. No digest is endorsed. A read-only local staging registry would require a reviewed change to both allowlists. The runner must reject index digests and verify the exact single-platform manifest, provenance and config digest before invoking this probe. The probe compares local Docker identity, without independently validating the registry or the host.

## Migration from example-minimal

| Feature | Expected change |
|---|---|
| User and home | Require numeric 1000:1000 and /home/coder. Seed a new owned volume, never mount a production home. |
| Administration | Remove sudo. Move package installation to reviewed build inputs. Drop all capabilities and set no-new-privileges. |
| Interactive use | Preserve Bash, Git, CA trust and curl. Confirm UTF-8, archive tools, jq and network diagnostics separately before promising parity. |
| Agent | Run the [template-provided script](https://github.com/coder/coder/blob/main/examples/templates/docker/main.tf) against the matching control plane. Keep the agent and its token out of image layers. No SSH daemon required. |
| State | The volume survives stop/start. Destroy the entire fixture after testing. No developer or universal toolchain is implied. |

## Fixture contract

1. Prepare an ephemeral single-user Coder control plane and a matching CLI, with reviewed versions and a disposable account. Use a private provisioner with a dedicated Docker daemon on a native amd64 VM. Never run this against shared infrastructure. Restrict egress to the HTTPS control plane, required relay and DNS. The access URL must resolve inside the container. The provisioner alone needs Docker access. Keep Terraform state, workspace environment and Coder session private.
2. Preload the verified candidate by exact platform digest on the daemon. Set IMAGE to its full reference and WORKSPACE to a new name matching `osi-qa-[a-z0-9]{8}`. Import this directory as a disposable template, supply the Terraform variable `image` from IMAGE, then provision WORKSPACE as the logged-in user. Confirm the CLI, daemon, host and workspace belong to this isolated run. Configure an outer job timeout, VM memory and disk caps and mandatory teardown even when provisioning fails.
3. From an empty private output directory run the following with REPO pointing to the checkout. The probe uses [coder ssh](https://coder.com/docs/reference/cli/ssh) twice and [restarts](https://coder.com/docs/reference/cli/restart) the workspace. It writes a unique Git repository under the disposable home. It checks for a replacement container using the same image, repeats the terminal checks and verifies the repository survived.

   ```sh
   python3 "$REPO/tests/e2e/workspace.py" "$IMAGE" "$WORKSPACE"
   ```

4. Require exit zero, fresh JSON stdout identifying the tested digest and a matching workspace.junit.xml. Discard old output on retry. Destroy workspace, template, home volume, account, control plane and ephemeral VM in the runner cleanup step. Treat any cleanup failure as a failed run.

The template requires an external fixture lifecycle. A successful probe alone leaves custom CA and TLS validation, full network policy, signal handling, native hardware attestation, upstream parity and Kubernetes checks outstanding. No live connectivity claim follows from the unit tests or Terraform validation.

The probe requires Coder CLI JSON output with workspace and latest build UUIDs, resources and agent status. It polls up to 12 times per connection, with a five-second command timeout and two seconds between attempts. The replacement build must have a new UUID and a connected agent. Docker inspection requires the original named local volume, all capabilities dropped, no added capability, no privileged mode and no-new-privileges. The shell also checks the effective and bounding capability masks and NoNewPrivs. JUnit records the platform digest, amd64 architecture and numeric GitHub run ID when available. The runner must independently authenticate these values before release.
