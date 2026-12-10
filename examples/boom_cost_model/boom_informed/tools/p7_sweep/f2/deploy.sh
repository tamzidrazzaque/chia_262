#!/bin/bash
# deploy.sh : copy the instance-side scripts (+ driver libs, boot binary, cyc) to the p7 instance via the manager
# (~/megaboom-driver/sweep/code), set up ~/p7/{sim,queue,results}, the @reboot cron, run boot_setup.sh.
# Idempotent. FireSim driver = the manager's staged ~/megaboom-driver/FireSim-f2.megaboom (sha256 checked).
set -e
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
K="-i ${F2_SSH_KEY:-$HOME/.ssh/f2_manager_key}"; M=ubuntu@${F2_MANAGER_HOST}; IP=192.168.1.240
MC=megaboom-driver/sweep/code
DRV=803e2cb59bd7ed49a140e27a720dadb3b60f70367757cacb6dae292c2a338107
put() { ssh $K $M "cat > ~/$MC/$2.part && mv ~/$MC/$2.part ~/$MC/$2" < "$1"; }
for f in runner.sh start_sim.sh ensure_runner.sh boot_setup.sh; do put $P/code/f2/$f $f; done
put $P/private/driver/libriscv.so libriscv.so; put $P/private/driver/libdwarf.so.1 libdwarf.so.1
put $P/private/boot/br-base-bin br-base-bin; put $P/private/boot/br-base-bin-dwarf br-base-bin-dwarf
ssh $K $M "cd ~/$MC && sha256sum ../../FireSim-f2.megaboom | grep -q $DRV && cp ../../FireSim-f2.megaboom FireSim-f2 && sha256sum * && \
  ssh -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts -o BatchMode=yes ubuntu@$IP 'mkdir -p ~/p7/sim ~/p7/queue ~/p7/results ~/p7/new' && \
  scp -q -i ${F2_FIRESIM_KEY:-~/firesim.pem} -o UserKnownHostsFile=~/megaboom-driver/sweep/known_hosts runner.sh start_sim.sh ensure_runner.sh boot_setup.sh FireSim-f2 libriscv.so libdwarf.so.1 br-base-bin br-base-bin-dwarf ubuntu@$IP:p7/new/" 2>&1 | grep -v '^Agent pid'
# atomic install (rename): a running runner.sh keeps its old inode; never overwrite a running script in place
$P/code/f2/inst2.sh 'cd ~/p7 && for f in runner.sh start_sim.sh ensure_runner.sh boot_setup.sh; do mv -f new/$f $f; done && for f in FireSim-f2 libriscv.so libdwarf.so.1 br-base-bin br-base-bin-dwarf; do cmp -s new/$f sim/$f && rm new/$f || { screen -ls | grep -q fsim0 && echo "driver running: $f not replaced" || mv -f new/$f sim/$f; }; done && chmod +x *.sh sim/FireSim-f2 && sha256sum sim/* && (crontab -l 2>/dev/null | grep -v p7/boot_setup; echo "@reboot sleep 30; bash /home/ubuntu/p7/boot_setup.sh") | crontab - && crontab -l'
grep -E 'FireSim-f2|libriscv|libdwarf|br-base-bin' $P/state/boot_driver.sha256
