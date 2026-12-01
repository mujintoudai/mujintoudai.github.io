#!/bin/sh
# PoC の起動：このフォルダを http://127.0.0.1:8899/ で配る
cd "$(dirname "$0")" && exec python3 -m http.server 8899 --bind 127.0.0.1
