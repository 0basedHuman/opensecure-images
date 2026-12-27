#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
[[ ${GITHUB_REPOSITORY:-} == 0basedHuman/opensecure-images && ${GITHUB_REF:-} == refs/heads/main ]]
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_EVENT_NAME:-} == workflow_dispatch ]]
[[ $(uname -sm) == 'Linux x86_64' ]]
work=$(mktemp -d "$RUNNER_TEMP/fixture.XXXXXXXX")
export DOCKER_CONFIG="$work/config" GOPROXY=off GOTOOLCHAIN=local CGO_ENABLED=0 GO111MODULE=off SOURCE_DATE_EPOCH=1704067200
mkdir "$DOCKER_CONFIG" "$work/context"
cp LICENSE tests/fixtures/build/Dockerfile "$work/context/"
cp "$(go env GOROOT)/LICENSE" "$work/context/GO-LICENSE"
go version
[[ $(go env GOVERSION) == go1.26.11 ]]
go build -buildvcs=false -trimpath -ldflags='-buildid=' -o "$work/context/probe" tests/fixtures/build/main.go
readelf -l "$work/context/probe" > "$work/elf"
if grep -q INTERP "$work/elf"; then exit 1; fi
# COPY preserves input mtimes even when image creation uses SOURCE_DATE_EPOCH.
touch -d "@$SOURCE_DATE_EPOCH" "$work/context/"*
sha256sum "$work/context/"*
docker buildx version
docker buildx build --platform linux/amd64 --network none --no-cache --provenance=false \
  --build-arg SOURCE_DATE_EPOCH --load --iidfile "$work/id" "$work/context"
id=$(cat "$work/id")
[[ $id =~ ^sha256:[0-9a-f]{64}$ ]]
docker image inspect "$id" | jq '.[0] | [.Created,.RootFS.Layers]'
docker image inspect "$id" | jq -e --arg id "$id" '.[0] |
  .Id==$id and .Architecture=="amd64" and .Os=="linux" and .Config.User=="65532:65532"
  and .Config.Entrypoint==["/probe"] and .Config.Labels["io.opensecure.scope"]=="fixture-only"
  and (.Config.Volumes|length)==0' >/dev/null
run_probe() {
  timeout 20 docker run --rm --pull=never --network none --read-only --cap-drop ALL \
    --security-opt no-new-privileges=true --memory 64m --memory-swap 64m --cpus 1 --pids-limit 32 "$id" "$1"
}
[[ $(run_probe check) == fixture-ok ]]
rc=0
run_probe invalid || rc=$?
[[ $rc == 64 ]]
echo "Nonroot runtime passed, bad input rejected with 64"
docker save -o "$work/image.tar" "$id"
python3 - "$work" <<'PY'
import os,sys
from pathlib import Path
from tempfile import TemporaryFile
from tools.ci_scanners import PINS,download,install
url,sha=PINS["syft"]
with TemporaryFile() as archive:
    download("https://github.com/"+url,archive,{"PATH":os.environ["PATH"]})
    install(archive,Path(sys.argv[1])/"syft",sha)
PY
SYFT_CHECK_FOR_APP_UPDATE=false "$work/syft" scan "docker-archive:$work/image.tar" \
  -o "syft-json=$work/packages.json" -o "cyclonedx-json=$work/bom.json" -o "spdx-json=$work/spdx.json"
jq -e 'any(.artifacts[]; .type=="go-module" and .name=="stdlib")' "$work/packages.json" >/dev/null
jq -e '.bomFormat=="CycloneDX" and (.components|length)>0' "$work/bom.json" >/dev/null
jq -e '.spdxVersion and (.packages|length)>0' "$work/spdx.json" >/dev/null
sha256sum "$work/bom.json" "$work/spdx.json"
docker image rm "$id" >/dev/null
echo "Disposable build tested and removed. Local image ID $id"
echo "image=$id" >> "$GITHUB_OUTPUT"
