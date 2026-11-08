#!/bin/sh
PATH=/usr/local/bin:/usr/bin:/bin
for dir in /home/*/.nvm/versions/node/*/bin; do
    [ -x "$dir/node" ] && PATH="$PATH:$dir"
done
export PATH
exec node "$1"
