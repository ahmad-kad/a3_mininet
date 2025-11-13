#!/usr/bin/env python3

from mininet.net import Mininet
from mininet.node import Node, Host
from mininet.log import setLogLevel, info
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mininet.net import Mininet as MininetType


class LinuxRouter(Node):
    def config(self, **params) -> None:
        super(LinuxRouter, self).config(**params)
        self.cmd('sysctl net.ipv4.ip_forward=1')
        self.cmd('sysctl net.ipv4.conf.all.proxy_arp=1')

    def terminate(self) -> None:
        self.cmd('sysctl net.ipv4.ip_forward=0')
        super(LinuxRouter, self).terminate()

def create_topology() -> 'MininetType':
    net = Mininet(topo=None, build=False, ipBase='10.0.0.0/8')

    h1 = net.addHost('h1', cls=Host, ip='10.0.0.1/24', defaultRoute=None)
    h2 = net.addHost('h2', cls=Host, ip='10.0.0.2/24', defaultRoute=None)
    h3 = net.addHost('h3', cls=Host, ip='10.0.2.2/24', defaultRoute=None)

    r1 = net.addHost('r1', cls=LinuxRouter, ip='10.0.0.3/24')
    r2 = net.addHost('r2', cls=LinuxRouter, ip='10.0.1.2/24')

    net.addLink(h1, r1, intfName1='h1-eth0', intfName2='r1-eth0',
                params1={'ip': '10.0.0.1/24'},
                params2={'ip': '10.0.0.3/24'})

    net.addLink(h2, r1, intfName1='h2-eth0', intfName2='r1-eth1',
                params1={'ip': '10.0.0.2/24'},
                params2={'ip': '10.0.0.4/24'})

    net.addLink(r1, r2, intfName1='r1-eth2', intfName2='r2-eth0',
                params1={'ip': '10.0.1.1/24'},
                params2={'ip': '10.0.1.2/24'})

    net.addLink(r2, h3, intfName1='r2-eth1', intfName2='h3-eth0',
                params1={'ip': '10.0.2.1/24'},
                params2={'ip': '10.0.2.2/24'})

    return net

def configure_routing(net: 'MininetType') -> None:
    info('*** Configuring static routing tables ***\n')

    r1, r2, h1, h2, h3 = net.get('r1', 'r2', 'h1', 'h2', 'h3')

    info('Configuring h1 routing...\n')
    h1.cmd('ip route add 10.0.1.0/24 via 10.0.0.3 dev h1-eth0')
    h1.cmd('ip route add 10.0.2.0/24 via 10.0.0.3 dev h1-eth0')

    info('Configuring h2 routing...\n')
    h2.cmd('ip route add 10.0.1.0/24 via 10.0.0.4 dev h2-eth0')
    h2.cmd('ip route add 10.0.2.0/24 via 10.0.0.4 dev h2-eth0')

    info('Configuring h3 routing...\n')
    h3.cmd('ip route add 10.0.0.0/24 via 10.0.2.1 dev h3-eth0')
    h3.cmd('ip route add 10.0.1.0/24 via 10.0.2.1 dev h3-eth0')

    info('Configuring r1 routing...\n')
    r1.cmd('ip route add 10.0.2.0/24 via 10.0.1.2 dev r1-eth2')
    r1.cmd('ip route add 10.0.0.1/32 dev r1-eth0')
    r1.cmd('ip route add 10.0.0.2/32 dev r1-eth1')

    info('Configuring r2 routing...\n')
    r2.cmd('ip route add 10.0.0.0/24 via 10.0.1.1 dev r2-eth0')

def test_connectivity(net: 'MininetType', result_file: str) -> None:
    info('*** Testing end-to-end connectivity ***\n')

    h1, h2, h3, r1, r2 = net.get('h1', 'h2', 'h3', 'r1', 'r2')

    with open(result_file, 'w') as f:
        f.write('Experiment 1: IP Routing Results\n')
        f.write('=' * 40 + '\n\n')

        f.write('Routing tables:\n')
        f.write('h1 routes:\n')
        f.write(h1.cmd('ip route show') + '\n')
        f.write('h2 routes:\n')
        f.write(h2.cmd('ip route show') + '\n')
        f.write('h3 routes:\n')
        f.write(h3.cmd('ip route show') + '\n')
        f.write('r1 routes:\n')
        f.write(r1.cmd('ip route show') + '\n')
        f.write('r2 routes:\n')
        f.write(r2.cmd('ip route show') + '\n\n')

        info('Testing h1 to h3...\n')
        result = h1.cmd('ping -c 1 10.0.2.2')
        f.write('h1 ping h3 (10.0.2.2):\n')
        f.write(result + '\n')

        info('Testing h2 to h3...\n')
        result = h2.cmd('ping -c 1 10.0.2.2')
        f.write('h2 ping h3 (10.0.2.2):\n')
        f.write(result + '\n')

        info('Testing h3 to h1...\n')
        result = h3.cmd('ping -c 1 10.0.0.1')
        f.write('h3 ping h1 (10.0.0.1):\n')
        f.write(result + '\n')

        info('Testing h3 to h2...\n')
        result = h3.cmd('ping -c 1 10.0.0.2')
        f.write('h3 ping h2 (10.0.0.2):\n')
        f.write(result + '\n')

def run_experiment1() -> None:
    setLogLevel('info')

    info('*** Starting Experiment 1: IP Routing ***\n')

    net = create_topology()
    net.build()
    net.start()

    try:
        configure_routing(net)
        time.sleep(2)
        test_connectivity(net, 'result1.txt')

        info('*** Experiment 1 completed. Results saved to result1.txt ***\n')

        net.waiting = True
        while net.waiting:
            try:
                time.sleep(1)
            except KeyboardInterrupt:
                net.waiting = False

    finally:
        net.stop()

if __name__ == '__main__':
    run_experiment1()
