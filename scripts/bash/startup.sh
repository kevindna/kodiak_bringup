python udp_tsi_host.py --uart /dev/ttyUSB1 mdio-link
./set_phy_rx_delay.sh
python udp_tsi_host.py --uart /dev/ttyUSB1 mdio-write  0x0 0x0100
python udp_tsi_host.py ping
#python udp_tsi_host.py set-select-invert 1
