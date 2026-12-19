#!/usr/bin/env bash
# Upstream smoke only. Never feed container output to the Actions command parser.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${GITHUB_EVENT_NAME:-} == workflow_dispatch ]]
[[ ${GITHUB_REPOSITORY:-} == 0basedHuman/opensecure-images && ${GITHUB_REF:-} == refs/heads/main ]]
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_ARCH:-} == X64 ]]
[[ $(uname -sm) == 'Linux x86_64' ]]

digest=sha256:0ee3bc530e6f4c083a1749b513293be6bf7fb12af51a1470bf1e23d933d9a9b8
config=sha256:9e721be57df7e19adbd8536f9dd94cfda35aa5c5cc90bb90b8fb9a14f232b34c
image="docker.io/codercom/example-minimal@$digest"
jq -e --arg digest "$digest" --arg config "$config" '
  .reference == "codercom/example-minimal:ubuntu-resolute-20261214" and
  .platform == "linux/amd64" and .digest == $digest and .config == $config and
  .user == "coder"
' docs/baseline/coder.json >/dev/null

# Use the hosted daemon only. Never forward runner credentials or session env.
export DOCKER_CONFIG
DOCKER_CONFIG=$(mktemp -d "$RUNNER_TEMP/anonymous.XXXXXXXX")
engine() {
  env -i PATH="$PATH" HOME="$DOCKER_CONFIG" DOCKER_CONFIG="$DOCKER_CONFIG" \
    timeout --kill-after=5s "$1" docker --host unix:///var/run/docker.sock "${@:2}"
}
cid=''
cleanup() {
  if [[ -n $cid ]]; then
    engine 20s container rm --force --volumes "$cid" >/dev/null || exit 1
  fi
  # The empty credential sandbox is under the runner-managed temporary directory.
}
trap cleanup EXIT
[[ $(engine 10s version --format '{{.Server.Os}}/{{.Server.Arch}}') == linux/amd64 ]]
engine 150s pull --platform linux/amd64 "$image" >/dev/null
engine 10s image inspect "$image" | jq -e --arg config "$config" '
  length == 1 and (.[0] | .Id == $config and .Architecture == "amd64" and
    .Os == "linux" and .Config.User == "coder" and (.Config.Volumes | length) == 0)
' >/dev/null

# Use the default image user. The unprivileged home is temporary by design.
probe=$(cat <<'SHELL'
    set -euo pipefail
    test "$(id -u):$(id -g)" = 1000:1000
    test "$(id -un)" = coder
    test "$HOME" = /home/coder
    test ! -e /var/run/docker.sock
    test ! -w /etc
    grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
    grep -Eq "^CapEff:[[:space:]]+0+$" /proc/self/status
    grep -Eq "^CapBnd:[[:space:]]+0+$" /proc/self/status
    test "$(locale charmap)" = UTF-8
    test -s /etc/ssl/certs/ca-certificates.crt
    curl --version >/dev/null
    /bin/sh -ec "test -w /tmp"
    git init -q .
    printf "offline fixture\n" > probe.txt
    git add probe.txt
    git -c user.name=Fixture -c user.email=qa@example.invalid commit -qm fixture
    test "$(git show HEAD:probe.txt)" = "offline fixture"
    test -z "$(git status --porcelain)"
SHELL
)
cid=$(engine 20s create --pull=never --platform linux/amd64 \
  --network none --read-only --cap-drop ALL --security-opt no-new-privileges=true \
  --pids-limit 64 --memory 256m --memory-swap 256m --cpus 1 \
  --ulimit nofile=256:256 --ulimit core=0:0 --log-driver none --no-healthcheck \
  --tmpfs /home/coder:rw,noexec,nosuid,nodev,size=16m,uid=1000,gid=1000,mode=0700 \
  --tmpfs /tmp:rw,noexec,nosuid,nodev,size=8m,mode=1777 \
  --workdir /home/coder --entrypoint /bin/bash "$image" --noprofile --norc -c "$probe")
[[ $cid =~ ^[0-9a-f]{64}$ ]]
engine 10s container inspect "$cid" | jq -e --arg config "$config" '
  .[0] | .Image == $config and all(.Mounts[]?; .Type == "tmpfs") and
  (.HostConfig | .NetworkMode == "none" and .ReadonlyRootfs == true and
   .Privileged == false and .CapDrop == ["ALL"] and (.CapAdd | length) == 0 and
   (.Tmpfs | keys) == ["/home/coder", "/tmp"])
' >/dev/null
engine 10s start "$cid" >/dev/null
status=$(engine 45s wait "$cid")
if [[ $status != 0 ]]; then
  echo 'Upstream probe exited unsuccessfully. Container output withheld.' >&2
  exit 1
fi
engine 10s container inspect "$cid" | jq -e '
  .[0].State | .Status == "exited" and .ExitCode == 0 and .OOMKilled == false
' >/dev/null
cleanup
trap - EXIT
printf 'Upstream workspace smoke passed for %s on linux/amd64\n' "$image"
printf 'Checked default user, privilege limits, shell, locale, CA bundle presence, curl and local Git commit.\n'
printf 'Temporary home only. No Coder agent, SSH, TLS handshake, persistence or release verification.\n'
