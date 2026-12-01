#!/usr/bin/env bash
cd ~/claudiopunt && git fetch -q origin main; git log --oneline origin/main -1; git diff --no-renames --name-status origin/main HEAD | awk '$1!="D"{print "/root/claudiopunt/"$2}' | tr '\n' ' '; echo
