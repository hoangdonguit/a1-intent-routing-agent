#!/bin/sh
set -eu
# These paths are private runtime copies, never original reference configs.
chown -R frr:frr /etc/frr
chmod 640 /etc/frr/frr.conf /etc/frr/daemons
exec /usr/lib/frr/docker-start
