FROM alpine/openssl:3.5.10@sha256:f401ae0371b85a817461243aed367f9381e71189c284c8939d6f0addd97ab002
COPY reproduce.sh /reproduce.sh
USER nobody
ENTRYPOINT ["sh", "/reproduce.sh"]
