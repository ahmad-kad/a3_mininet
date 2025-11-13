#!/usr/bin/env python3

from mininet.net import Mininet
from mininet.node import Host, OVSKernelSwitch
from mininet.log import setLogLevel, info
from mininet.util import quietRun
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mininet.net import Mininet as MininetType


def create_topology() -> 'MininetType':
    net = Mininet(topo=None, build=False)

    h1 = net.addHost('h1', cls=Host, ip='10.0.0.1/24')
    h2 = net.addHost('h2', cls=Host, ip='10.0.0.2/24')
    h3 = net.addHost('h3', cls=Host, ip='10.0.0.3/24')

    s1 = net.addSwitch('s1', cls=OVSKernelSwitch)
    s2 = net.addSwitch('s2', cls=OVSKernelSwitch)

    net.addLink(h1, s1, intfName1='h1-eth0', intfName2='s1-eth1')
    net.addLink(s1, s2, intfName1='s1-eth2', intfName2='s2-eth1')
    net.addLink(s2, h3, intfName1='s2-eth2', intfName2='h3-eth0')
    net.addLink(h2, s1, intfName1='h2-eth0', intfName2='s1-eth3')

    return net


def test_connectivity(net: 'MininetType', result_file: str, phase: str) -> None:
    h1, h2, h3 = net.get('h1', 'h2', 'h3')

    with open(result_file, 'a' if phase == 'after' else 'w') as f:
        if phase == 'before':
            f.write('Experiment 2: SDN Results\n')
            f.write('=' * 40 + '\n\n')

        f.write(f'{phase.upper()} FLOW RULES:\n\n')

        result = h1.cmd('ping -c 1 10.0.0.3')
        f.write('h1 ping h3 (10.0.0.3):\n')
        f.write(result + '\n')

        result = h2.cmd('ping -c 1 10.0.0.3')
        f.write('h2 ping h3 (10.0.0.3):\n')
        f.write(result + '\n')


def configure_flow_rules(result_file: str) -> None:
    info('*** Installing SDN flow rules ***\n')

    with open(result_file, 'a') as f:
        f.write('\nFlow configuration commands:\n')

        # Switch s1 flows

        # Drop all traffic from h2 (port 3)
        cmd1 = 'sudo ovs-ofctl add-flow s1 priority=100,in_port=3,actions=drop'
        quietRun(cmd1)
        f.write(cmd1 + '\n')

        # Forward h1->s2: from port 1 to port 2 (s1-s2 link)
        cmd2 = 'sudo ovs-ofctl add-flow s1 priority=50,in_port=1,actions=output:2'
        quietRun(cmd2)
        f.write(cmd2 + '\n')

        # Forward s2->h1: from port 2 back to port 1
        cmd3 = 'sudo ovs-ofctl add-flow s1 priority=50,in_port=2,actions=output:1'
        quietRun(cmd3)
        f.write(cmd3 + '\n')

        # Switch s2 flows

        # Forward h3->s1: from port 2 to port 1
        cmd4 = 'sudo ovs-ofctl add-flow s2 priority=50,in_port=2,actions=output:1'
        quietRun(cmd4)
        f.write(cmd4 + '\n')

        # Forward s1->h3: from port 1 to port 2
        cmd5 = 'sudo ovs-ofctl add-flow s2 priority=50,in_port=1,actions=output:2'
        quietRun(cmd5)
        f.write(cmd5 + '\n')


def run_experiment2() -> None:
    setLogLevel('info')
    info('*** Starting Experiment 2: SDN ***\n')

    net = create_topology()
    net.build()
    net.start()

    try:
        test_connectivity(net, 'result2.txt', 'before')

        configure_flow_rules('result2.txt')

        time.sleep(1)

        test_connectivity(net, 'result2.txt', 'after')

        info('*** Experiment 2 completed. Results saved to result2.txt ***\n')

        net.waiting = True
        while net.waiting:
            try:
                time.sleep(1)
            except KeyboardInterrupt:
                net.waiting = False

    finally:
        net.stop()


if __name__ == '__main__':
    run_experiment2()