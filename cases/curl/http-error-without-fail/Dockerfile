# This image ships both curl and Python, which serves the test responses.
FROM python:3.12.3-bookworm@sha256:25dee7f137aa44c4962d21346385737eb81954b6f06f519fcc348b67f6483d3c
COPY reproduce.sh /reproduce.sh
USER nobody
ENTRYPOINT ["bash", "/reproduce.sh"]
