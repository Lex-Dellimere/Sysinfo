#!/usr/bin/env python3
"""Writes tests/fixtures/linux: a small fake /proc, /sys, /etc and /run tree.

Run from the project root: python3 tools/make_fixtures.py
The values are made up; tests/fixture_test.mettle checks them exactly.
"""
import os
import shutil
import struct

ROOT = os.path.join("tests", "fixtures", "linux")


def put(path, text, mode="w"):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, mode) as f:
        f.write(text)


def link(path, target):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    os.symlink(target, full)


def proc_stat_line(pid, comm, state, ppid, utime, stime, prio, nice, threads, start, vsize, rss):
    rest = [state, ppid, pid, pid, 0, -1, 4194304, 100, 0, 0, 0, utime, stime, 0, 0,
            prio, nice, threads, 0, start, vsize, rss, 18446744073709551615]
    return "%d (%s) %s\n" % (pid, comm, " ".join(str(x) for x in rest))


def main():
    shutil.rmtree(ROOT, ignore_errors=True)

    # ---- system
    put("proc/sys/kernel/hostname", "fixture-host\n")
    put("proc/sys/kernel/ostype", "Linux\n")
    put("proc/sys/kernel/osrelease", "6.1.0-fixture\n")
    put("proc/sys/kernel/arch", "x86_64\n")
    put("proc/uptime", "12345.67 50000.00\n")
    put("proc/loadavg", "0.50 1.00 1.50 2/345 6789\n")
    put("etc/os-release", 'PRETTY_NAME="Fixture Linux 1.0 (test)"\nNAME="Fixture Linux"\n'
        'VERSION_ID="1.0"\nID=fixture\n# a comment\nHOME_URL=\'https://example.org/\'\n')
    rec = bytearray(384)
    utmp = bytearray()
    for t in (7, 8, 7):          # USER_PROCESS, DEAD_PROCESS, USER_PROCESS
        r = bytearray(rec)
        struct.pack_into("<h", r, 0, t)
        utmp += r
    put("run/utmp", bytes(utmp), "wb")

    # ---- CPU
    put("proc/stat",
        "cpu  10000 500 3000 80000 1000 200 300 0 0 0\n"
        + "".join("cpu%d 2500 125 750 20000 250 50 75 0 0 0\n" % k for k in range(4))
        + "intr 123456 1 2 3\nctxt 987654\nbtime 1700000000\nprocesses 5000\n"
        "procs_running 2\nprocs_blocked 0\nsoftirq 1000 1 2\n")
    info = ""
    for k in range(4):
        info += ("processor\t: %d\nvendor_id\t: GenuineIntel\nmodel name\t: Fixture CPU 3000 @ 3.00GHz\n"
                 "cpu MHz\t\t: %s\nphysical id\t: 0\ncore id\t\t: %d\n\n") % (k, ["2400.000", "2500.000", "2600.000", "3100.500"][k], k % 2)
    put("proc/cpuinfo", info)
    for k in range(4):
        base = "sys/devices/system/cpu/cpu%d/" % k
        put(base + "topology/core_id", "%d\n" % (k % 2))
        put(base + "topology/physical_package_id", "0\n")
        if k < 3:   # cpu3 has no cpufreq: its MHz comes from cpuinfo
            put(base + "cpufreq/scaling_cur_freq", "%d\n" % (2400000 + 100000 * k))
            put(base + "cpufreq/cpuinfo_min_freq", "800000\n")
            put(base + "cpufreq/cpuinfo_max_freq", "4200000\n")

    # ---- sensors (hwmon10 must sort after hwmon2)
    h = "sys/class/hwmon/hwmon0/"
    put(h + "name", "coretemp\n")
    put(h + "temp1_input", "55000\n"); put(h + "temp1_label", "Package id 0\n")
    put(h + "temp1_crit", "100000\n"); put(h + "temp1_max", "90000\n")
    put(h + "temp2_input", "50000\n"); put(h + "temp2_label", "Core 0\n")
    put(h + "temp3_input", "52000\n"); put(h + "temp3_label", "Core 1\n")
    h = "sys/class/hwmon/hwmon1/"
    put(h + "name", "nvme\n")
    put(h + "temp1_input", "38850\n"); put(h + "temp1_label", "Composite\n")
    put(h + "temp1_crit", "84850\n"); put(h + "temp1_max", "81850\n"); put(h + "temp1_min", "-273150\n")
    h = "sys/class/hwmon/hwmon2/"
    put(h + "name", "it8792\n")
    put(h + "fan1_input", "1200\n"); put(h + "fan1_min", "300\n")
    put(h + "in0_input", "1200\n"); put(h + "in0_label", "Vcore\n")
    put(h + "power1_average", "15000000\n"); put(h + "power1_cap", "65000000\n")
    put(h + "curr1_input", "1500\n")
    put(h + "pwm1", "128\n")
    h = "sys/class/hwmon/hwmon10/"
    put(h + "name", "acpitz\n")
    put(h + "temp1_input", "27800\n")

    # ---- memory
    put("proc/meminfo",
        "MemTotal:       16000000 kB\nMemFree:         2000000 kB\nMemAvailable:    8000000 kB\n"
        "Buffers:          500000 kB\nCached:          4000000 kB\nSwapCached:            0 kB\n"
        "Shmem:            300000 kB\nSReclaimable:     200000 kB\nSwapTotal:       4000000 kB\n"
        "SwapFree:        3000000 kB\nHugePages_Total:       0\n")
    put("proc/vmstat", "nr_free_pages 100\npswpin 100\npswpout 200\n")

    # ---- disks
    put("proc/self/mounts",
        "sysfs /sys sysfs rw,nosuid 0 0\nproc /proc proc rw 0 0\n/dev/sda1 / ext4 rw,relatime 0 0\n"
        "/dev/sda2 /mnt/my\\040disk ext4 ro,relatime 0 0\ntmpfs /run tmpfs rw 0 0\n"
        "pool/data /data zfs rw,xattr 0 0\n")
    put("proc/filesystems", "nodev\tsysfs\nnodev\tproc\nnodev\ttmpfs\n\text4\nnodev\tzfs\n\tvfat\n")
    put("proc/diskstats",
        "   8       0 sda 1000 10 20000 500 2000 20 40000 800 0 1200 1300 0 0 0 0\n"
        "   8       1 sda1 900 5 18000 400 1800 10 36000 700 0 1000 1100 0 0 0 0\n"
        "   7       0 loop0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0\n")
    put("sys/class/block/sda1/partition", "1\n")
    put("sys/class/block/sda/size", "1000000\n")

    # ---- network
    put("proc/net/dev",
        "Inter-|   Receive                                                |  Transmit\n"
        " face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop fifo colls carrier compressed\n"
        "    lo:    5000      50    0    0    0     0          0         0     5000      50    0    0    0     0       0          0\n"
        "  eth0: 1000000    2000    1    2    0     0          0         0   500000    1500    3    4    0     0       0          0\n")
    put("proc/net/sockstat", "sockets: used 300\nTCP: inuse 10 orphan 1 tw 5 alloc 12 mem 3\nUDP: inuse 4 mem 2\n"
        "UDPLITE: inuse 0\nRAW: inuse 0\nFRAG: inuse 0 memory 0\n")
    put("proc/net/sockstat6", "TCP6: inuse 3\nUDP6: inuse 2\nUDPLITE6: inuse 0\nRAW6: inuse 0\nFRAG6: inuse 0 memory 0\n")
    for name, mac, mtu, idx, flags, oper, speed in (
            ("lo", "00:00:00:00:00:00", 65536, 1, "0x9", "unknown", None),
            ("eth0", "00:11:22:33:44:55", 1500, 2, "0x1003", "up", 1000)):
        b = "sys/class/net/%s/" % name
        put(b + "address", mac + "\n")
        put(b + "mtu", "%d\n" % mtu)
        put(b + "ifindex", "%d\n" % idx)
        put(b + "flags", flags + "\n")
        put(b + "operstate", oper + "\n")
        if speed is not None:
            put(b + "speed", "%d\n" % speed)

    # ---- processes
    put("etc/passwd", "root:x:0:0:root:/root:/bin/bash\n# comment\nalice:x:1000:1000:Alice:/home/alice:/bin/bash\n")
    put("etc/group", "root:x:0:\nalice:x:1000:\n")
    procs = [
        # pid, comm, state, ppid, utime, stime, prio, nice, threads, start, vsize, rss, uid, cmdline
        (1, "systemd", "S", 0, 300, 200, 20, 0, 1, 10, 20000000, 1000, 0, b"/sbin/init\0splash\0"),
        (7, "kworker/0:1-events", "I", 2, 0, 5, 20, 0, 1, 20, 0, 0, 0, b""),
        (42, "bash", "S", 1, 150, 50, 20, 0, 1, 5000, 10000000, 500, 1000, b"-bash\0"),
        (43, "my (weird) app", "R", 42, 10, 0, 15, -5, 4, 6000, 30000000, 2000, 1000,
         b"/opt/app/bin/my-weird-app\0--flag\0x\0"),
        (44, "defunct", "Z", 42, 1, 1, 20, 0, 1, 6100, 0, 0, 1000, b""),
        (45, "averyveryverylo", "S", 1, 0, 0, 39, 19, 2, 7000, 4000000, 100, 1001,
         b"/usr/bin/averyveryverylongname\0"),
    ]
    for (pid, comm, state, ppid, ut, stt, prio, nice, thr, start, vsz, rss, uid, cmd) in procs:
        b = "proc/%d/" % pid
        put(b + "stat", proc_stat_line(pid, comm, state, ppid, ut, stt, prio, nice, thr, start, vsz, rss))
        put(b + "statm", "%d %d %d 10 0 200 0\n" % (vsz // 4096, rss, rss // 2))
        put(b + "status", "Name:\t%s\nState:\t%s\nPPid:\t%d\nUid:\t%d\t%d\t%d\t%d\nGid:\t%d\t%d\t%d\t%d\n"
            % (comm[:15], state, ppid, uid, uid, uid, uid, uid, uid, uid, uid))
        put(b + "cmdline", cmd, "wb")
    put("proc/42/io", "rchar: 100000\nwchar: 50000\nsyscr: 10\nsyscw: 5\nread_bytes: 4096\n"
        "write_bytes: 8192\ncancelled_write_bytes: 0\n")
    for fd in ("0", "1", "2"):
        put("proc/42/fd/" + fd, "")
    link("proc/42/exe", "/usr/bin/bash")

    # ---- GPUs
    amd = "sys/devices/pci0000:00/0000:03:00.0/"
    put(amd + "vendor", "0x1002\n"); put(amd + "device", "0x73bf\n")
    put(amd + "gpu_busy_percent", "37\n")
    put(amd + "mem_info_vram_used", "1073741824\n"); put(amd + "mem_info_vram_total", "8589934592\n")
    link(amd + "driver", "../../../bus/pci/drivers/amdgpu")
    put(amd + "hwmon/hwmon5/temp1_input", "61000\n")
    put(amd + "hwmon/hwmon5/power1_average", "120000000\n")
    put(amd + "hwmon/hwmon5/power1_cap", "200000000\n")
    put(amd + "hwmon/hwmon5/freq1_input", "2100000000\n")
    put(amd + "hwmon/hwmon5/freq2_input", "1000000000\n")
    intel = "sys/devices/pci0000:00/0000:00:02.0/"
    put(intel + "vendor", "0x8086\n"); put(intel + "device", "0x46a6\n")
    link(intel + "driver", "../../../bus/pci/drivers/i915")
    put(intel + "hwmon/hwmon6/temp1_input", "45000\n")
    put(intel + "hwmon/hwmon6/energy1_input", "5000000\n")
    link("sys/class/drm/card0/device", "../../../devices/pci0000:00/0000:03:00.0")
    link("sys/class/drm/card1/device", "../../../devices/pci0000:00/0000:00:02.0")
    put("sys/class/drm/card1/gt_cur_freq_mhz", "1300\n")
    put("sys/class/drm/card0-DP-1/status", "connected\n")
    put("sys/class/drm/renderD128/dev", "226:128\n")
    put("proc/driver/nvidia/gpus/0000:01:00.0/information",
        "Model: \t\t NVIDIA Fixture GPU\nIRQ:   \t\t 100\nBus Type: \t PCIe\n")
    put("usr/share/hwdata/pci.ids",
        "# fixture excerpt in pci.ids format\n1002  Fixture AMD\n\t73bf  Fixture Radeon 6800\n"
        "\t\t1002 0e3a  Fixture Subsystem\n8086  Fixture Intel\n\t46a6  Fixture Iris Xe\n"
        "10de  Fixture NVIDIA\n\n# classes\nC 03  Display controller\n")

    # ---- power supplies
    ps = "sys/class/power_supply/"
    put(ps + "AC/type", "Mains\n"); put(ps + "AC/online", "0\n")
    b = ps + "BAT0/"
    for k, v in (("type", "Battery"), ("status", "Discharging"), ("present", "1"), ("capacity", "80"),
                 ("energy_now", "40000000"), ("energy_full", "50000000"), ("energy_full_design", "60000000"),
                 ("power_now", "10000000"), ("voltage_now", "12000000"), ("cycle_count", "123"),
                 ("technology", "Li-ion"), ("model_name", "Fixture Pack"), ("manufacturer", "Fixture Cells")):
        put(b + k, v + "\n")
    b = ps + "BAT1/"
    for k, v in (("type", "Battery"), ("status", "Charging"), ("charge_now", "2000000"),
                 ("charge_full", "4000000"), ("charge_full_design", "5000000"),
                 ("current_now", "-1500000"), ("voltage_now", "11000000"), ("technology", "Li-poly")):
        put(b + k, v + "\n")
    b = ps + "hidpp_battery_0/"
    put(b + "type", "Battery\n"); put(b + "scope", "Device\n"); put(b + "capacity", "50\n")


if __name__ == "__main__":
    main()
