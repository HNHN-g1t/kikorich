#!/bin/bash
# usage: el_fetch.sh < list   (lines: NAME SESSION/GEN SIGNATURE) -> audio/raw/NAME.mp3
: "${ELEVEN_WS:?set ELEVEN_WS to the ElevenLabs workspace id (from the signed URL)}"
B="https://elevenlabsusercontent.com/database/workspace/$ELEVEN_WS/content_generation"
EXP=${EXP:-1796482800}
cd "$(dirname "$0")/../audio/raw"
while read -r n p s; do [ -z "$n" ] && continue
  curl -sS -f -o "$n.mp3" "$B/$p/content.mp3?Expires=$EXP&KeyName=assets-cdn-key-1&Signature=$s" && echo "$n $(stat -c%s "$n.mp3")"
done
