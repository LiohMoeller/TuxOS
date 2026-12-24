FROM debian:sid
COPY scripts/install-build-deps /install-build-deps
RUN apt-get update && DEBIAN_FRONTEND=noninteractive sh /install-build-deps flatpak gir1.2-flatpak-1.0 python3-gi gnupg gpgv curl ca-certificates
RUN mkdir -p /usr/share/tuxos && cd /usr/share/tuxos && curl -fLsS --retry 3 https://dl.flathub.org/repo/flathub.flatpakrepo >flathub.flatpakrepo && echo '3371dd250e61d9e1633630073fefda153cd4426f72f4afa0c3373ae2e8fea03a  flathub.flatpakrepo' | sha256sum -c -
COPY config/flathub.py /seed.py
COPY tools/test-flathub /check
USER nobody
CMD ["/bin/bash","/check"]
