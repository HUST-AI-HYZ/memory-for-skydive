# The release image with the patched files on top, so that every installed package is the same.
ARG RELEASE
FROM ${RELEASE}
COPY --chown=mirix:mirix mirix/ ./mirix/
