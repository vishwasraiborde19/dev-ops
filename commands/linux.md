# Linux commands

Handy commands for the lab's Ubuntu 22.04 VMs and the Proxmox host. Everything here is standard Linux; the lab
extras (Proxmox, NFS, containers) are at the end.

Conventions: `UPPERCASE` words are values you fill in. Commands that change or destroy things are marked
**(changes)** or **(destructive)**; read them before pasting. Most need `sudo`.

Contents: [System](#system-info) · [Files](#files-and-directories) · [Search and text](#search-and-text) ·
[Permissions and users](#permissions-and-users) · [Processes](#processes) · [systemd and logs](#systemd-and-logs) ·
[Disks](#disks-and-filesystems) · [Network](#network) · [SSH](#ssh) · [Packages](#packages-debian--ubuntu) ·
[Scheduling](#scheduling) · [Troubleshooting](#troubleshooting-recipes) · [Containers](#containers) ·
[Proxmox](#proxmox-host) · [NFS](#nfs)

---

## System info

```bash
hostnamectl                                  # hostname, OS, kernel, virtualization
cat /etc/os-release                          # distro and version
uname -a                                     # kernel
uptime                                       # time up and load averages (1, 5, 15 min)
lscpu | head -20                             # CPU model and core count (nproc = just the count)
free -h                                      # memory and swap
df -hT                                       # disk space per filesystem, with type
lsblk -f                                     # disks, partitions, filesystems, mount points
ip -br a                                     # interfaces and IPs, one line each
who -b                                       # last boot time
timedatectl                                  # clock, timezone, NTP sync status
sudo dmidecode -t system | head              # hardware vendor/model (on a VM: the hypervisor)
```

## Files and directories

```bash
ls -lah                                      # long, all (dotfiles), human sizes
ls -lt | head                                # newest first
tree -L 2                                    # directory tree two levels deep (apt install tree)
pwd; cd -                                    # where am I; back to the previous directory
mkdir -p a/b/c                               # create nested directories
cp -a SRC DST                                # copy preserving permissions, times, symlinks
mv OLD NEW
rm -r DIR                                    # (destructive) no recycle bin; check with ls first
ln -s TARGET LINKNAME                        # symbolic link
stat FILE                                    # size, permissions, owner, timestamps
file FILE                                    # what kind of file is it
du -sh DIR                                   # size of one directory
du -xh --max-depth=1 / 2>/dev/null | sort -h # what is eating the disk (stay on this filesystem)
ncdu /                                       # interactive version (apt install ncdu)
find . -name '*.log' -mtime +30              # files older than 30 days
find . -type f -size +100M                   # files over 100 MB
find . -name '*.tmp' -delete                 # (destructive) delete matches; run without -delete first
find . -type f -exec chmod 644 {} +          # run a command on every match
tar -czf backup.tar.gz DIR                   # create a gzip archive
tar -xzf backup.tar.gz -C /target/dir        # extract (add -v to list; tar -tzf to list without extracting)
zip -r a.zip DIR; unzip a.zip
rsync -avh --progress SRC/ USER@HOST:/DST/   # copy/sync, resumable; trailing slash on SRC = its contents
rsync -avh --delete SRC/ DST/                # (destructive) make DST an exact mirror, removing extras
scp FILE USER@HOST:/path/                    # simple copy over SSH
sha256sum FILE                               # checksum (compare with `sha256sum -c file.sha256`)
```

## Search and text

```bash
grep -rIn "text" DIR                         # recursive, skip binaries, show line numbers
grep -rIil "text" DIR                        # only file names, case-insensitive
grep -v "noise" file                         # lines NOT matching
grep -E "a|b" file                           # extended regex; -C 3 shows 3 lines of context
rg "text"                                    # ripgrep: faster, respects .gitignore (apt install ripgrep)
head -n 20 file; tail -n 50 file
tail -f /var/log/syslog                      # follow a file as it grows (tail -F survives rotation)
less +F file                                 # follow in less; Ctrl-C to scroll, F to follow again, q to quit
wc -l file                                   # count lines
sort file | uniq -c | sort -rn | head        # most frequent lines
cut -d: -f1,3 /etc/passwd                    # fields by delimiter
awk '{print $1, $NF}' file                   # first and last column
awk -F, '$3 > 100 {print $1}' data.csv       # filter rows
sed -n '10,20p' file                         # print lines 10-20
sed -i 's/old/new/g' file                    # (changes) edit in place; try without -i first
diff -u a b                                  # what differs; `diff -rq dirA dirB` compares folders
jq '.items[] | .name' file.json              # query JSON (apt install jq)
yq '.spec.replicas' file.yaml                # query YAML (mikefarah yq)
tr -d '\r' < dos.txt > unix.txt              # strip Windows line endings
xargs -n1 -P4 CMD < list.txt                 # run CMD for each line, 4 at a time
column -t -s, file.csv                       # tidy a CSV into columns
```

## Permissions and users

```bash
id; groups                                   # who am I and which groups
sudo -l                                      # what may I run with sudo
chmod 640 FILE                               # rw-r----- ; u=user g=group o=others, r=4 w=2 x=1
chmod u+x script.sh                          # make executable
chmod -R g+rwX DIR                           # recursive; capital X sets x only on directories
chown USER:GROUP FILE                        # (changes) change owner; add -R for a tree
umask                                        # default permission mask for new files
sudo adduser NAME                            # (changes) interactive new user
sudo usermod -aG GROUP NAME                  # (changes) add to a group (-a is essential: without it groups are replaced)
sudo passwd NAME                             # (changes)
sudo deluser NAME                            # (destructive) remove the account (--remove-home deletes the home dir)
sudo visudo                                  # edit sudoers safely (validates before saving)
sudo -u NAME CMD                             # run a command as another user
getent passwd NAME                           # look a user up (also works for LDAP/SSO users)
last -n 10; lastb -n 10                      # recent logins; failed logins (sudo)
sudo chage -l NAME                           # password ageing info
```

## Processes

```bash
ps aux --sort=-%mem | head                   # biggest memory users
ps aux --sort=-%cpu | head                   # biggest CPU users
ps -ef --forest                              # process tree
pgrep -af NAME                               # find by name, with full command line
top                                          # q quit, M sort by memory, P by CPU, 1 per-core view
htop                                         # nicer top (apt install htop)
kill PID                                     # (changes) ask politely (SIGTERM)
kill -9 PID                                  # (destructive) force; no cleanup, last resort
pkill -f PATTERN                             # (destructive) kill by pattern; check with pgrep -af first
nice -n 10 CMD; renice 10 -p PID             # lower priority for heavy jobs
CMD &                                        # run in background; `jobs`, `fg`, `bg`
nohup CMD > out.log 2>&1 &                   # keep running after you log out
tmux new -s work                             # persistent terminal session; detach Ctrl-b d, reattach `tmux attach -t work`
lsof -p PID                                  # files a process has open
lsof -i :8080                                # who is using port 8080
sudo strace -p PID -f -e trace=network       # what is this process doing (syscalls)
timeout 30 CMD                               # stop CMD after 30 s
watch -n 2 'CMD'                             # re-run every 2 seconds
```

## systemd and logs

```bash
systemctl status SERVICE                     # state, last log lines, PID
sudo systemctl start|stop|restart SERVICE    # (changes)
sudo systemctl reload SERVICE                # re-read config without dropping connections (if supported)
sudo systemctl enable --now SERVICE          # (changes) start now and at boot
sudo systemctl disable --now SERVICE         # (changes)
systemctl is-active SERVICE; systemctl is-enabled SERVICE
systemctl --failed                           # everything that has failed
systemctl list-units --type=service --state=running
systemctl list-timers                        # scheduled systemd timers
systemctl cat SERVICE                        # the unit file(s) in effect
sudo systemctl edit SERVICE                  # (changes) add an override without touching the packaged unit
sudo systemctl daemon-reload                 # after editing unit files
systemd-analyze blame | head                 # what slows boot down

journalctl -u SERVICE                        # logs of one service
journalctl -u SERVICE -f                     # follow
journalctl -u SERVICE --since "1 hour ago" -p warning
journalctl -b                                # this boot (-b -1 = previous boot)
journalctl -p err -b                         # errors since boot
journalctl -k                                # kernel messages (same as dmesg)
journalctl --disk-usage                      # how big are the logs
sudo journalctl --vacuum-time=7d             # (destructive) drop logs older than 7 days
dmesg -T | tail -30                          # kernel ring buffer with readable timestamps
```

## Disks and filesystems

```bash
lsblk -f                                     # the map: disks -> partitions -> filesystems
sudo blkid                                   # UUIDs and types (use UUIDs in /etc/fstab)
findmnt                                      # mounts as a tree; `findmnt /path` for one
df -hT; df -i                                # space; and inodes (full inodes also means "disk full")
mount | column -t | grep -v cgroup | head
sudo mount /dev/sdb1 /mnt/data               # (changes) mount; `sudo umount /mnt/data` to unmount
sudo mount -a                                # test /etc/fstab: mounts everything listed, errors if wrong
findmnt --verify                             # validate /etc/fstab without mounting
sudo fdisk -l                                # partition tables
sudo mkfs.ext4 /dev/sdb1                     # (destructive) format; erases the partition
sudo resize2fs /dev/sdb1                     # (changes) grow ext4 to fill the partition
sudo growpart /dev/sda 3                     # (changes) grow partition 3 into free space (cloud-guest-utils)
sudo pvs; sudo vgs; sudo lvs                 # LVM overview (physical, volume groups, logical volumes)
sudo lvextend -r -L +10G /dev/VG/LV          # (changes) grow a logical volume AND its filesystem
sudo lvextend -r -l +100%FREE /dev/VG/LV     # (changes) use all free space in the volume group
iostat -x 1 3                                # per-disk load (apt install sysstat); look at %util and await
sudo smartctl -a /dev/sda                    # disk health (apt install smartmontools)
sudo fstrim -av                              # (changes) tell SSDs which blocks are free
```

## Network

```bash
ip -br a                                     # addresses
ip r                                         # routes (default via ... is the gateway)
ip route get 1.1.1.1                         # which interface/source IP would be used
ip -s link show eth0                         # packet and error counters
ss -tulpn                                    # listening TCP/UDP ports and the process (sudo for process names)
ss -tn state established '( dport = :443 )'  # connections to a port
ss -s                                        # socket summary
ping -c 4 HOST
mtr -rw HOST                                 # ping + traceroute combined (apt install mtr-tiny)
traceroute HOST
dig +short HOST                              # DNS lookup (apt install dnsutils); dig @8.8.8.8 HOST to pick a server
dig -x 192.168.1.173                         # reverse lookup
resolvectl status                            # which DNS servers this host uses
getent hosts HOST                            # resolve the way applications do (includes /etc/hosts)
curl -I URL                                  # response headers only
curl -sv URL -o /dev/null                    # verbose: DNS, TLS, headers
curl -k URL                                  # skip TLS verification (testing only)
curl --resolve host.example:443:192.168.1.50 https://host.example/    # test a vhost against a specific IP
curl -s -o /dev/null -w '%{http_code} %{time_total}s\n' URL           # status code and timing
curl -fsSL URL | less                        # read a script BEFORE you pipe it to a shell
wget -c URL                                  # download, resumable
nc -zv HOST 443                              # is a TCP port reachable
nc -l 8080                                   # listen on a port (quick test)
sudo tcpdump -ni eth0 port 53                # watch packets (DNS here); add -c 20 to stop after 20, -w file.pcap to save
sudo nmap -sn 192.168.1.0/24                 # which hosts are up (own network only)
sudo nmap -p 22,80,443 HOST                  # which ports are open
sudo iptables -L -n -v                       # firewall rules (legacy view)
sudo nft list ruleset                        # nftables rules
sudo ufw status verbose                      # Ubuntu firewall; `sudo ufw allow 22/tcp` to open a port
cat /etc/netplan/*.yaml                      # Ubuntu network config
sudo netplan try                             # (changes) apply with automatic rollback if you lose the connection
sudo netplan apply                           # (changes) apply for good
hostname -I                                  # just the IPs
```

## SSH

```bash
ssh USER@HOST
ssh -p 2222 USER@HOST
ssh -i ~/.ssh/KEY USER@HOST
ssh-keygen -t ed25519 -C "comment"           # make a key pair (no -N "" for a person's key: set a passphrase)
ssh-copy-id USER@HOST                        # (changes) install your public key on the host
ssh-keygen -R HOST                           # remove a stale entry from known_hosts (after a VM was rebuilt)
ssh-keyscan -H HOST >> ~/.ssh/known_hosts    # trust a host key non-interactively (verify the fingerprint first)
ssh -L 8080:localhost:80 USER@HOST           # local forward: localhost:8080 -> port 80 on HOST
ssh -L 9090:10.0.0.5:9090 USER@JUMP          # forward through a jump host to a third machine
ssh -R 9000:localhost:3000 USER@HOST         # remote forward: HOST:9000 -> your port 3000
ssh -D 1080 USER@HOST                        # SOCKS proxy on localhost:1080
ssh -J JUMP USER@TARGET                      # jump host in one command
ssh USER@HOST 'CMD'                          # run one command; add -t for an interactive one (sudo prompts, top)
ssh -o StrictHostKeyChecking=accept-new USER@HOST      # accept first-seen keys, still fail on changes
ssh-add -l                                   # keys loaded in the agent
eval "$(ssh-agent -s)" && ssh-add ~/.ssh/KEY # start an agent and load a key
```

`~/.ssh/config` saves typing:

```
Host web-01
    HostName 192.168.1.42
    User vishwas
    IdentityFile ~/.ssh/id_ed25519
```

## Packages (Debian / Ubuntu)

```bash
sudo apt update                              # refresh package lists
apt list --upgradable
sudo apt upgrade                             # (changes) install available updates
sudo apt install PKG                         # (changes)
sudo apt remove PKG                          # (changes) keep config files
sudo apt purge PKG                           # (destructive) also remove config files
sudo apt autoremove                          # (changes) remove packages nothing needs
apt search WORD; apt show PKG
apt-cache policy PKG                         # installed vs available version, which repo
dpkg -l | grep PKG                           # is it installed
dpkg -L PKG                                  # files a package installed
dpkg -S /path/to/file                        # which package owns a file
sudo apt-mark hold PKG                       # (changes) never upgrade it (e.g. kubelet, containerd); `unhold` to release
apt-mark showhold
sudo apt install -f                          # repair broken dependencies
ls /var/log/apt/; tail /var/log/apt/history.log     # what was installed when
sudo needrestart                             # services still running old libraries after an upgrade
cat /var/run/reboot-required 2>/dev/null     # exists if a reboot is needed
sudo snap list; sudo snap refresh            # snaps
# RHEL family, for reference: sudo dnf check-update | sudo dnf install PKG | rpm -qa | grep PKG
```

## Scheduling

```bash
crontab -l                                   # my cron jobs
crontab -e                                   # (changes) edit them
# m h dom mon dow  command      e.g.  */5 * * * * /usr/local/bin/job.sh >> /var/log/job.log 2>&1
sudo ls /etc/cron.d /etc/cron.daily          # system cron
grep CRON /var/log/syslog | tail             # did it run
systemctl list-timers --all                  # systemd timers
echo "reboot" | sudo at 03:00                # (changes) one-off job (apt install at)
```

## Troubleshooting recipes

```bash
# "the machine is slow"
uptime; vmstat 1 5                           # load; r (runnable) > cores or high wa (io wait) points the way
top -o %MEM                                  # then: ps aux --sort=-%cpu | head
iostat -x 1 3                                # disk saturated?
free -h; swapon --show                       # swapping?
journalctl -k | grep -i -E "oom|out of memory"   # did the kernel kill something for memory?

# "disk is full"
df -h; df -i
sudo du -xh / --max-depth=2 2>/dev/null | sort -h | tail -15
sudo journalctl --disk-usage; sudo du -sh /var/log /var/lib/docker /var/lib/containerd 2>/dev/null
sudo lsof +L1                                # deleted-but-still-open files holding space; restart the owner to free it

# "port/service not reachable"
ss -tulpn | grep :PORT                       # is anything listening, and on which address (127.0.0.1 = local only)
curl -sv http://HOST:PORT/ -o /dev/null      # from the client side
sudo ufw status; sudo iptables -L -n | head  # firewall
ping -c2 HOST; ip route get HOST

# "service fails to start"
systemctl status SERVICE -l --no-pager
journalctl -u SERVICE -b --no-pager | tail -50
systemctl cat SERVICE                        # what exactly is being run, as which user

# "who changed this / what happened"
last -n 20; sudo journalctl --since "1 hour ago" | less
sudo grep -r "pattern" /var/log/ 2>/dev/null | tail
ls -lt /etc | head                           # recently modified config
```

Limits and kernel settings:

```bash
ulimit -n                                    # open-file limit of this shell
cat /proc/PID/limits                         # limits of a running process
sysctl -a 2>/dev/null | grep NAME            # find a kernel setting
sudo sysctl -w net.ipv4.ip_forward=1         # (changes) until reboot; put it in /etc/sysctl.d/99-x.conf to keep it
sudo sysctl --system                         # reload all sysctl files
cat /proc/meminfo | head; cat /proc/loadavg
```

## Containers

```bash
docker ps -a                                 # containers (running and stopped)
docker images
docker logs -f --tail 100 NAME
docker exec -it NAME sh
docker inspect NAME | jq '.[0].State'
docker stats --no-stream
docker run --rm -it IMAGE sh                 # throwaway container
docker build -t NAME:TAG .
docker tag NAME:TAG REGISTRY/PROJECT/NAME:TAG
docker push REGISTRY/PROJECT/NAME:TAG
docker login 192.168.1.173                   # Harbor (HTTP registry must be in daemon.json "insecure-registries")
docker system df                             # where did the disk go
docker system prune                          # (destructive) stopped containers, dangling images, unused networks
docker system prune -a --volumes             # (destructive) much more: all unused images AND volumes
docker compose up -d; docker compose logs -f; docker compose down        # `down -v` also deletes volumes (destructive)
docker compose ps; docker compose pull
```

## Proxmox host

Run on the Proxmox node (shell or SSH).

```bash
pveversion -v | head                         # Proxmox and kernel versions
qm list                                      # VMs: id, name, status, memory
pct list                                     # LXC containers
qm status VMID; qm config VMID               # state; full configuration
qm start VMID                                # (changes)
qm shutdown VMID                             # (changes) clean shutdown through the guest agent / ACPI
qm stop VMID                                 # (destructive) hard power-off
qm reboot VMID
qm snapshot VMID NAME --description "before upgrade"      # (changes)
qm listsnapshot VMID
qm rollback VMID NAME                        # (destructive) discards everything since the snapshot
qm delsnapshot VMID NAME                     # (destructive)
qm clone VMID NEWID --name NAME --full       # (changes)
qm guest cmd VMID network-get-interfaces     # IPs from the guest agent
qm terminal VMID                             # serial console (Ctrl-O to leave)
vzdump VMID --storage STORAGE --mode snapshot --compress zstd    # (changes) back up a VM
pvesm status                                 # storages and free space
pvesh get /cluster/resources --type vm       # API from the shell
pvecm status                                 # cluster / quorum
journalctl -u pveproxy -u pvedaemon --since "1 hour ago"
```

## NFS

Lab NAS (`192.168.1.13`) exports NFS outside Kubernetes; Longhorn data lives on the same node.

```bash
# on the server
sudo exportfs -v                             # what is exported, to whom, with which options
sudo exportfs -ra                            # (changes) re-read /etc/exports
sudo systemctl status nfs-server
cat /etc/exports
sudo ss -tn state established '( sport = :2049 )'      # connected clients
# on a client
showmount -e 192.168.1.13                    # exports offered by the server
sudo mount -t nfs 192.168.1.13:/EXPORT /mnt/nfs        # (changes)
mount | grep nfs; nfsstat -m                 # mounted NFS shares and their options
sudo umount -f /mnt/nfs                      # (changes) force when the server is gone; `-l` lazy as a last resort
```

Use `/etc/fstab` entries with `_netdev,nofail` for NFS so a down NAS cannot block boot.
