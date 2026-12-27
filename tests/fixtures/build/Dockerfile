# SPDX-License-Identifier: Apache-2.0
FROM scratch
COPY --chmod=0555 probe /probe
COPY --chmod=0444 LICENSE GO-LICENSE /licenses/
LABEL org.opencontainers.image.title="OpenSecure offline QA fixture" \
      io.opensecure.scope="fixture-only"
USER 65532:65532
ENTRYPOINT ["/probe"]
