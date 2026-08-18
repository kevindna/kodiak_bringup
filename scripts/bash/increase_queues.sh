#!/bin/bash
sudo ip link set enx00249b3f135a txqueuelen 4096 # Increase TX queue in kernel
sudo ethtool -G  enx00249b3f135a rx 4096  # Increase RX queue size on NIC
