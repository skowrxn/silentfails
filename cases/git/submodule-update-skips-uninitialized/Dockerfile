FROM alpine/git:v2.54.1@sha256:27279f417b0d0f6267fe22468fb12ecc2dd84783e6b44a6642d1c31f61e174b7
COPY reproduce.sh /reproduce.sh
USER nobody
ENTRYPOINT ["sh", "/reproduce.sh"]
