#!/bin/sh
set -e
# Virtual screen: the browser runs headed, but without a physical monitor.
exec xvfb-run -a -s "-screen 0 ${SCREEN_SIZE:-1920x1080x24} -nolisten tcp" "$@"