# Kubernetes commands

Handy `kubectl`, `helm` and node-level commands. Written for the lab cluster (`proxmox01`: Kubernetes 1.27,
containerd, Calico, MetalLB pool `192.168.1.230-250`, Longhorn and NFS storage, Harbor over plain HTTP), but
everything except the "Lab" section works on any cluster.

Conventions: `NS` = namespace, `POD`, `DEP`, `NODE` are names you fill in. Commands that change or destroy
things are marked **(changes)** or **(destructive)**; read them before pasting.

Contents: [Setup](#setup) · [Look around](#look-around) · [Filter and format](#filter-and-format) ·
[Create and apply](#create-and-apply) · [Workloads](#workloads) · [Debug](#debug) · [Networking](#networking) ·
[Storage](#storage) · [Config and secrets](#config-and-secrets) · [RBAC](#rbac) · [Nodes](#nodes) ·
[Clean up](#clean-up) · [Helm](#helm) · [On a node](#on-a-node-containerd-kubelet) · [Lab](#lab-specifics)

---

## Setup

```bash
alias k=kubectl                              # add to ~/.bashrc; `complete -o default -F __start_kubectl k` for tab completion
source <(kubectl completion bash)            # tab completion (zsh: kubectl completion zsh)

kubectl config get-contexts                  # clusters you can talk to
kubectl config current-context
kubectl config use-context CONTEXT           # (changes) switch cluster
kubectl config set-context --current --namespace=NS     # (changes) default namespace for this context
kubectl config view --minify                 # the active context only (tokens are hidden)
KUBECONFIG=~/.kube/a:~/.kube/b kubectl config view --flatten > merged.yaml   # merge kubeconfigs
export KUBECONFIG=~/.kube/config             # which file kubectl reads
```

## Look around

```bash
kubectl cluster-info
kubectl version                              # client and server versions
kubectl get nodes -o wide                    # roles, versions, internal IPs, OS, runtime
kubectl get ns
kubectl get all -n NS                        # pods, services, deployments, replicasets (not configmaps, secrets, PVCs)
kubectl get pods -A                          # every namespace
kubectl get pods -A -o wide                  # + node and pod IP
kubectl get pods -w                          # watch changes live
kubectl describe pod POD -n NS               # events at the bottom explain most problems
kubectl get events -n NS --sort-by=.lastTimestamp
kubectl get events -A --field-selector type=Warning
kubectl top nodes                            # needs metrics-server
kubectl top pods -A --sort-by=memory
kubectl api-resources                        # every resource type and its short name
kubectl api-resources --namespaced=false     # cluster-wide kinds (nodes, PVs, storageclasses, CRDs)
kubectl explain deployment.spec.strategy     # built-in docs for any field
kubectl get crd                              # custom resource definitions installed
```

## Filter and format

```bash
kubectl get pods -l app=web                  # label selector
kubectl get pods -l 'app in (web,api),tier!=db'
kubectl get pods --field-selector=status.phase!=Running -A
kubectl get pods --field-selector spec.nodeName=NODE -A      # everything on one node
kubectl get pods --show-labels
kubectl get pods -o name                     # pod/xxx lines, easy to pipe
kubectl get pod POD -o yaml                  # full object (also -o json)
kubectl get pods -o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName,STATUS:.status.phase,IP:.status.podIP
kubectl get pods -A --sort-by='.status.containerStatuses[0].restartCount'     # restarts, highest last
kubectl get pods -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}: {.spec.containers[*].image}{"\n"}{end}'
kubectl get svc -A | grep LoadBalancer       # services with an external IP
kubectl get deploy -A -o json | jq -r '.items[] | "\(.metadata.namespace)/\(.metadata.name) \(.spec.replicas)"'
```

## Create and apply

```bash
kubectl apply -f file.yaml                   # (changes) create or update
kubectl apply -f dir/ -R                     # a folder, recursively
kubectl apply -k overlay/                    # (changes) kustomize
kubectl kustomize overlay/                   # render without applying
kubectl diff -f file.yaml                    # what apply would change
kubectl apply -f file.yaml --dry-run=server  # validate against the API server, change nothing
kubectl create deployment web --image=nginx:1.27 --replicas=2 --dry-run=client -o yaml > web.yaml   # generate YAML
kubectl create job once --image=busybox -- echo hello
kubectl create cronjob tick --image=busybox --schedule='*/5 * * * *' -- date
kubectl create namespace NS
kubectl expose deployment web --port=80 --type=ClusterIP
kubectl replace --force -f file.yaml         # (destructive) delete + recreate, for immutable fields
kubectl delete -f file.yaml                  # (destructive)
```

## Workloads

```bash
kubectl scale deploy DEP --replicas=3                         # (changes)
kubectl rollout status deploy/DEP
kubectl rollout history deploy/DEP
kubectl rollout restart deploy/DEP                            # (changes) rolling restart, e.g. to pick up a new secret
kubectl rollout undo deploy/DEP                               # (changes) back to the previous revision
kubectl rollout undo deploy/DEP --to-revision=2
kubectl set image deploy/DEP CONTAINER=image:tag              # (changes)
kubectl set env deploy/DEP KEY=value                          # (changes)
kubectl set resources deploy/DEP --limits=memory=256Mi --requests=cpu=50m
kubectl autoscale deploy DEP --min=2 --max=5 --cpu-percent=70
kubectl edit deploy DEP                                       # (changes) opens $EDITOR
kubectl patch deploy DEP -p '{"spec":{"replicas":1}}'         # (changes)
kubectl label pod POD tier=web                                # add; `tier-` removes
kubectl annotate deploy DEP owner=me --overwrite
kubectl get rs -l app=web                                     # replicasets behind a deployment
kubectl get job,cronjob
kubectl create job --from=cronjob/NAME manual-run-1           # run a cronjob now
```

## Debug

```bash
kubectl logs POD -n NS                       # add -f to follow, --tail=100, --since=10m, -c CONTAINER
kubectl logs POD --previous                  # logs of the crashed container
kubectl logs -l app=web --all-containers --prefix --tail=50   # several pods at once
kubectl logs deploy/DEP -f
kubectl exec -it POD -n NS -- sh             # shell in a pod (bash if the image has it); -c CONTAINER
kubectl exec POD -- env                      # one command
kubectl port-forward pod/POD 8080:80         # localhost:8080 -> pod port 80 (also svc/NAME, deploy/NAME)
kubectl cp NS/POD:/path/file ./file          # copy out (and `./file NS/POD:/path/` to copy in)
kubectl run tmp --rm -it --image=nicolaka/netshoot -- bash    # throwaway pod with curl, dig, tcpdump, ...
kubectl run tmp --rm -it --image=busybox:1.36 --restart=Never -- sh
kubectl debug -it POD --image=busybox:1.36 --target=CONTAINER # ephemeral container next to a running one
kubectl debug node/NODE -it --image=busybox:1.36              # shell on a node (host fs under /host)
kubectl get pod POD -o jsonpath='{.status.containerStatuses[*].lastState}'   # why did it restart?
kubectl get pod POD -o jsonpath='{.status.reason}{" "}{.status.message}'
kubectl auth can-i create pods -n NS         # am I allowed?
```

Reading a stuck pod:

| Status | First thing to run |
|---|---|
| `Pending` | `kubectl describe pod POD` and read Events: no node fits (CPU/memory, taints, node selector) or the PVC is unbound |
| `ContainerCreating` | `describe pod`: mounting a volume, or pulling a big image |
| `ImagePullBackOff` / `ErrImagePull` | wrong name or tag, or no credentials. See [Lab: pulling from Harbor](#harbor-image-pulls) |
| `CrashLoopBackOff` | `kubectl logs POD --previous`; then `describe pod` for the exit code (137 = killed, often out of memory) |
| `Completed` / `Error` | a Job's pod: `kubectl logs POD` |
| `Evicted` | node ran out of memory or disk: `kubectl describe node NODE` (look at Conditions) |
| `Terminating` for long | a finalizer or a dead node; see [Clean up](#clean-up) |

DNS check from inside the cluster:

```bash
kubectl run dns --rm -it --image=busybox:1.36 --restart=Never -- nslookup kubernetes.default
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system logs -l k8s-app=kube-dns --tail=30
```

## Networking

```bash
kubectl get svc -A -o wide
kubectl get endpoints SVC -n NS              # empty = the selector matches no ready pod
kubectl get endpointslices -n NS
kubectl get ingress -A
kubectl get networkpolicy -A
kubectl describe svc SVC -n NS               # selector, ports, endpoints
kubectl port-forward svc/SVC 8080:80 -n NS
kubectl get svc -A --field-selector spec.type=LoadBalancer
kubectl run curl --rm -it --image=curlimages/curl --restart=Never -- curl -sv http://SVC.NS.svc.cluster.local:80
```

Service DNS names: `SVC.NS.svc.cluster.local`; pods in the same namespace can use just `SVC`.

## Storage

```bash
kubectl get pv,pvc -A
kubectl get sc                               # storage classes; (default) marks the default
kubectl describe pvc PVC -n NS               # Pending? the events say why
kubectl patch sc NAME -p '{"metadata":{"annotations":{"storageclass.kubernetes.io/is-default-class":"true"}}}'   # (changes) make default
kubectl patch sc OLD  -p '{"metadata":{"annotations":{"storageclass.kubernetes.io/is-default-class":"false"}}}'  # (changes) and un-default the old one
kubectl patch pvc PVC -n NS -p '{"spec":{"resources":{"requests":{"storage":"5Gi"}}}}'   # (changes) grow a volume (class needs allowVolumeExpansion)
kubectl get pv -o custom-columns=NAME:.metadata.name,SIZE:.spec.capacity.storage,CLAIM:.spec.claimRef.name,RECLAIM:.spec.persistentVolumeReclaimPolicy,STATUS:.status.phase
kubectl patch pv PV -p '{"spec":{"persistentVolumeReclaimPolicy":"Retain"}}'   # (changes) keep the data if the PVC is deleted
```

## Config and secrets

```bash
kubectl get cm,secret -n NS
kubectl create configmap app-cfg --from-file=app.properties --from-literal=MODE=prod -n NS
kubectl create secret generic db --from-literal=password='S3cret' -n NS
kubectl get secret db -n NS -o jsonpath='{.data.password}' | base64 -d; echo     # read a secret value
kubectl get secret db -n NS -o json | jq '.data | map_values(@base64d)'          # all values, decoded
kubectl create secret docker-registry regcred --docker-server=REGISTRY --docker-username=USER --docker-password='PASSWORD' -n NS
kubectl create secret tls site-tls --cert=tls.crt --key=tls.key -n NS
kubectl get cm app-cfg -n NS -o yaml
kubectl rollout restart deploy/DEP -n NS     # pods only re-read env-var config on restart
```

Never paste real secret values into chat, tickets or a git repo. Fill the placeholders from your password manager.

## RBAC

```bash
kubectl auth can-i --list -n NS                              # everything I may do here
kubectl auth can-i delete pods -n NS --as=system:serviceaccount:NS:SA
kubectl create serviceaccount SA -n NS
kubectl create token SA -n NS --duration=1h                  # short-lived token (1.24+)
kubectl create role pod-reader --verb=get,list,watch --resource=pods -n NS
kubectl create rolebinding SA-reads --role=pod-reader --serviceaccount=NS:SA -n NS
kubectl create clusterrolebinding ME-admin --clusterrole=cluster-admin --user=ME    # (changes) powerful; be sure
kubectl get rolebinding,clusterrolebinding -A -o wide | grep -i SUBJECT
```

## Nodes

```bash
kubectl describe node NODE                   # capacity, allocated resources, conditions, taints, events
kubectl top node NODE
kubectl cordon NODE                          # (changes) stop scheduling new pods here
kubectl uncordon NODE                        # (changes)
kubectl drain NODE --ignore-daemonsets --delete-emptydir-data     # (changes) evict pods before maintenance
kubectl taint nodes NODE key=value:NoSchedule                     # (changes) add a taint
kubectl taint nodes NODE key=value:NoSchedule-                    # (changes) trailing "-" removes it
kubectl label node NODE disk=ssd             # `disk-` removes
kubectl get nodes --show-labels
kubectl get node NODE -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}'
kubectl delete node NODE                     # (destructive) remove a dead node object (drain first if it is alive)
```

Node maintenance routine: `cordon` -> `drain` -> do the work/reboot -> `uncordon`.

## Clean up

```bash
kubectl delete pod POD -n NS                                  # (destructive) the controller makes a new one
kubectl delete pod POD -n NS --grace-period=0 --force         # (destructive) last resort for a stuck pod
kubectl delete pods -A --field-selector=status.phase=Failed   # (destructive) Evicted / failed pods
kubectl delete pods -A --field-selector=status.phase=Succeeded # (destructive) finished job pods
kubectl delete ns NS                                          # (destructive) everything inside it
kubectl delete deploy,svc,cm -l app=web -n NS                 # (destructive) by label
kubectl delete -f dir/ --wait=false
# namespace stuck in Terminating, last resort (removes finalizers; leftover objects may leak):
kubectl get ns NS -o json | jq '.spec.finalizers=[]' | kubectl replace --raw "/api/v1/namespaces/NS/finalize" -f -
```

## Helm

```bash
helm repo add NAME URL && helm repo update
helm search repo prometheus                                   # search added repos (helm search hub for Artifact Hub)
helm show values REPO/CHART > values.yaml                     # defaults to edit
helm install REL REPO/CHART -n NS --create-namespace -f values.yaml      # (changes)
helm upgrade --install REL REPO/CHART -n NS -f values.yaml    # (changes) idempotent: install or upgrade
helm upgrade --install REL REPO/CHART -n NS --version 1.2.3 --atomic --timeout 5m   # roll back automatically on failure
helm list -A
helm status REL -n NS
helm get values REL -n NS                                     # what you set
helm get values REL -n NS --all                               # + chart defaults
helm get manifest REL -n NS                                   # the YAML that was applied
helm history REL -n NS
helm rollback REL 2 -n NS                                     # (changes)
helm template REL REPO/CHART -f values.yaml | less            # render locally, change nothing
helm diff upgrade REL REPO/CHART -f values.yaml               # needs the helm-diff plugin
helm uninstall REL -n NS                                      # (destructive)
```

## On a node (containerd, kubelet)

Run on the node itself over SSH. `crictl` talks to containerd directly, so it works when the API server does not.

```bash
sudo crictl ps                               # running containers (-a includes exited)
sudo crictl pods
sudo crictl images
sudo crictl logs CONTAINER_ID                # add --tail 100 -f
sudo crictl inspect CONTAINER_ID | less
sudo crictl stats
sudo crictl pull IMAGE                       # (changes) pull through containerd, the same path kubelet uses
sudo crictl pull --creds 'USER:PASSWORD' REGISTRY/PROJECT/REPO:TAG       # with credentials
sudo crictl rmi IMAGE                        # (destructive) remove an image
sudo crictl rmi --prune                      # (destructive) remove images no container uses (frees disk)

systemctl status kubelet containerd
sudo journalctl -u kubelet -f                # kubelet logs: pod start failures, eviction, cert problems
sudo journalctl -u kubelet --since "30 min ago" -p warning
sudo journalctl -u containerd --since "30 min ago"
sudo systemctl restart kubelet               # (changes) pods keep running
sudo systemctl restart containerd            # (changes) briefly disturbs the node's containers
sudo cat /etc/containerd/config.toml | grep -n -A3 registry     # registry mirrors / insecure registries
sudo ls /etc/containerd/certs.d/             # per-registry config (hosts.toml)
sudo kubeadm certs check-expiration          # on a control-plane node: when do the cluster certs expire?
ls /etc/kubernetes/manifests/                # static pods: apiserver, controller-manager, scheduler, etcd
df -h /var/lib/containerd /var/lib/kubelet   # image and pod disk space
```

## Lab specifics

Facts about this lab: cluster `proxmox01` (control plane `.20`, `.21`, `.51`), Calico, MetalLB pool
`192.168.1.230-250`, Longhorn UI `192.168.1.240`, Harbor `192.168.1.173` over HTTP (project `infracanary`),
namespaces `platform`, `monitoring`, `longhorn-system`, `metallb-system`, `infra-canary`. Addresses and the
reasons behind them are in `arch/README.md`.

### Harbor image pulls

The cluster pulls from Harbor over plain HTTP, so containerd needs an HTTP mirror entry on every node
(see `infra-installers/harbour/runbook.md`, section 3).

```bash
# 1. does a node's containerd accept the registry? (run on the node)
sudo crictl pull --creds 'robot$infracanary+ROBOT:SECRET' 192.168.1.173/infracanary/infra-canary:0.2.0
# 2. give a namespace a pull secret, then reference it from the deployment (imagePullSecrets: harbor-pull)
kubectl -n NS create secret docker-registry harbor-pull --docker-server=192.168.1.173 \
  --docker-username='robot$infracanary+ROBOT' --docker-password='SECRET'
# 3. confirm what the pod really failed with
kubectl -n NS describe pod POD | sed -n '/Events:/,$p'
```

### LoadBalancer addresses (MetalLB)

```bash
kubectl get svc -A --field-selector spec.type=LoadBalancer    # which IPs are taken: .230 .231 .232 .240 in use, .241 reserved
kubectl -n metallb-system get pods                            # speakers (one per node) and the controller
kubectl -n metallb-system get ipaddresspools,l2advertisements # MetalLB 0.13+ (CRD configuration)
kubectl -n metallb-system logs -l component=speaker --tail=30
```

### Storage (Longhorn and NFS)

```bash
kubectl -n longhorn-system get pods                           # manager, driver, ui, instance-manager
kubectl -n longhorn-system get volumes.longhorn.io            # health, robustness, which node
kubectl -n longhorn-system get nodes.longhorn.io              # per-node schedulable / disk status
kubectl -n longhorn-system get replicas.longhorn.io | head
kubectl get sc                                                # longhorn is the default; nfs for shared dirs
kubectl get pv -o custom-columns=NAME:.metadata.name,CLASS:.spec.storageClassName,SIZE:.spec.capacity.storage,CLAIM:.spec.claimRef.name
# UI: http://192.168.1.240   (volumes, replicas, snapshots)
```

Longhorn data lives on the storage-only NAS node by design (ADR 0002): before draining that node, check that
volumes have replicas elsewhere in the Longhorn UI.

### Monitoring

```bash
kubectl -n monitoring get pods                                # kube-prometheus-stack forwarding to the central Prometheus
kubectl -n monitoring port-forward svc/NAME 9090:9090         # look at one component locally
kubectl top nodes && kubectl top pods -A --sort-by=memory | head
```

### Cluster lifecycle (kubespray through Semaphore)

The cluster is built and changed by the Semaphore templates (kubespray preflight, deploy, add workers), not by
hand. For what node-level commands may be run, and how to add a node, see
`infra-installers/semaphore/playbooks-library/kubernetes/README.md`.
