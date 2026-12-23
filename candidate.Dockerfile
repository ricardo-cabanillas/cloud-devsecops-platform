ARG BASE
FROM ${BASE}
USER root
RUN apk upgrade --no-cache busybox busybox-binsh sqlite-libs ssl_client
USER 10001:10001
