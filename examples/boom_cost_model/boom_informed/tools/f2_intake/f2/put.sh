#!/bin/bash
# put.sh LOCAL REMOTE_PATH  : copy a file to the manager via ssh pipe (manager bashrc prints to stdout, breaking scp/sftp)
exec ssh -i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key} ubuntu@${F2_MANAGER_HOST} "cat > '$2'" < "$1"
