sudo ip link set enx00249b3f135a down
sudo ip addr flush dev enx00249b3f135a
sudo ip link set enx00249b3f135a up
sudo sysctl -w net.ipv6.conf.enx00249b3f135a.disable_ipv6=1
sudo ip addr add 192.168.1.1/24 dev enx00249b3f135a
