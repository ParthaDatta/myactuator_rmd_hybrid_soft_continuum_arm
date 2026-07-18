# myactuator_rmd_hybrid_soft_continuum_arm
This is the repository used for the motor configuration used for the Hybrid Soft Continuum arm project. We used myactuator  X8-120 motor. This repository is used to test, and run the experiments using the X8-120 motor

# Dual MYACTUATOR RMD-X8-120-E Control on Ubuntu 20.04

A reproducible SocketCAN setup for configuring, probing, and simultaneously controlling two MYACTUATOR RMD-X8-P20-120-E motors from one Linux USB-CAN adapter.

> [!IMPORTANT]
> This guide documents the configuration that was validated on Ubuntu 20.04 with a Candlelight-compatible `gs_usb` adapter, a 1 Mbit/s CAN bus, motor IDs `1` and `2`, and firmware `2025070202`.

## Contents

- [System configuration](#system-configuration)
- [Repository files](#repository-files)
- [Motor configuration](#motor-configuration)
- [CAN and power wiring](#can-and-power-wiring)
- [Ubuntu setup](#ubuntu-setup)
- [Communication check](#communication-check)
- [Single-motor test](#single-motor-test)
- [Simultaneous two-motor test](#simultaneous-two-motor-test)
- [Validated result](#validated-result)
- [Troubleshooting](#troubleshooting)
- [References](#references)

## System configuration

| Item | Validated configuration |
|---|---|
| Motors | 2 x MYACTUATOR RMD-X8-P20-120-E |
| Motor 1 | CAN ID `1` |
| Motor 2 | CAN ID `2` |
| Motor firmware | `2025070202` |
| Host | Ubuntu 20.04 |
| CAN adapter | Candlelight-compatible USB-CAN |
| Linux driver | `gs_usb` |
| Network interface | `can0` |
| CAN bitrate | `1,000,000 bit/s` |
| Python binding | `myactuator_rmd_py` |
| Position sequence | `0 -> +60 -> 0 -> -60 -> 0 deg` |
| Speed limit | `10 deg/s` |

The X8-120-E variant supports CAN and EtherCAT. This implementation uses CAN only; the EtherCAT ports are not used as a bridge between motors.

## Repository files

```text
myactuator_x8_dual_can_guide/
├── README.md
├── scripts/
│   ├── setup_can.sh
│   ├── probe_motors.sh
│   ├── test_single_motor.py
│   └── test_dual_motor.py
├── logs/
│   └── successful_dual_motor_run.txt
└── report/
    ├── myactuator_dual_can_setup.tex
    └── myactuator_dual_can_setup.pdf
```

- [`setup_can.sh`](scripts/setup_can.sh) configures `can0` and verifies that the controller starts in `ERROR-ACTIVE`.
- [`probe_motors.sh`](scripts/probe_motors.sh) sends one status request to each motor.
- [`test_single_motor.py`](scripts/test_single_motor.py) runs one motor through `0 -> +60 -> 0 -> -60 -> 0`.
- [`test_dual_motor.py`](scripts/test_dual_motor.py) runs both motors through the same sequence simultaneously.
- [`successful_dual_motor_run.txt`](logs/successful_dual_motor_run.txt) is the complete validated terminal output.
- [`myactuator_dual_can_setup.pdf`](report/myactuator_dual_can_setup.pdf) is the typeset technical note.

## Motor configuration

Configure each motor separately with the MYACTUATOR Windows setup software before placing both motors on the same bus.

| Parameter | Motor 1 | Motor 2 |
|---|---:|---:|
| Communication mode | CAN | CAN |
| CAN ID | `1` | `2` |
| CAN bitrate | `1 Mbit/s` | `1 Mbit/s` |

For each motor:

1. Connect the motor to the official Windows configuration interface.
2. Read the motor information.
3. Perform calibration only when required for first-time setup or when the software reports an encoder/commutation problem.
4. Set the CAN ID and bitrate.
5. Save the configuration.
6. Remove motor power, disconnect the Windows interface, and then power the motor again.

> [!CAUTION]
> Do not connect two motors with the same CAN ID to the shared bus.

## CAN and power wiring

Both motors were independently powered. The CAN adapter entered the network through Motor 2, and Motor 2's output-side CAN conductors continued to Motor 1.

```mermaid
flowchart LR
    PC[Ubuntu 20.04] -->|USB| CAN[Candlelight USB-CAN]
    CAN -->|CAN_H, CAN_L, GND| M2[Motor 2\nCAN ID 2]
    M2 -->|CAN_H, CAN_L, GND| M1[Motor 1\nCAN ID 1]
    P2[48 V supply 2] --> M2
    P1[48 V supply 1] --> M1
```

### Inter-motor connection

| Motor 2 output | Motor 1 input |
|---|---|
| CAN_H | CAN_H |
| CAN_L | CAN_L |
| GND | GND |
| VCC | Not connected; insulate the conductor |

The two independent positive supply outputs are not connected together. CAN ground is shared between the USB-CAN adapter and both motor drives.

### Termination

Place a 120-ohm termination at each physical end of the CAN bus. With all power removed, a correctly terminated bus measures approximately 60 ohms between CAN_H and CAN_L.

| Resistance across CAN_H/CAN_L | Interpretation |
|---:|---|
| 55-65 ohms | Two 120-ohm terminations |
| About 120 ohms | One termination |
| About 40 ohms | Three terminations |
| Near 0 ohms | Short circuit |
| Open/high resistance | Missing termination or broken path |

> [!WARNING]
> Keep the 48 V cutoff accessible. A software stop command cannot be guaranteed after a physical CAN communication failure.

## Ubuntu setup

### Install base tools

```bash
sudo apt update
sudo apt install -y can-utils iproute2 build-essential cmake \
    python3 python3-pip python3-venv python3-pybind11 python3-setuptools
```

### Install the motor SDK

The tested Python scripts use the `myactuator_rmd_py` binding supplied by the `myactuator_rmd` SDK.

```bash
git clone https://github.com/2b-t/myactuator_rmd.git ~/myactuator_rmd
python3 -m venv ~/rmd_env
source ~/rmd_env/bin/activate
python -m pip install --upgrade pip
python -m pip install ~/myactuator_rmd
```

Confirm that the adapter is present:

```bash
lsusb | grep 1d50:606f
```

A Candlelight-compatible adapter normally appears similar to:

```text
1d50:606f OpenMoko, Inc. candleLight USB to CAN adapter
```

Confirm the Linux driver:

```bash
ethtool -i can0
```

The tested adapter reported:

```text
driver: gs_usb
```

### Configure `can0`

```bash
./scripts/setup_can.sh
```

Equivalent commands:

```bash
sudo ip link set can0 down 2>/dev/null
sudo ip link set can0 type can bitrate 1000000
sudo ip link set can0 up
ip -details -statistics link show can0
```

Continue only when the interface reports:

```text
can state ERROR-ACTIVE
bitrate 1000000
```

## Communication check

Open Terminal 1:

```bash
candump -e -x -t a can0
```

Open Terminal 2:

```bash
./scripts/probe_motors.sh
```

The expected frame pairs are:

```text
Motor 1: TX 141 -> RX 241
Motor 2: TX 142 -> RX 242
```

The status requests used by the probe script are:

```bash
cansend can0 141#9C00000000000000
cansend can0 142#9C00000000000000
```

Do not start a motion test when either response is absent or when `can0` has changed to `ERROR-PASSIVE`.

## Single-motor test

Activate the Python environment:

```bash
source ~/rmd_env/bin/activate
```

Test Motor 1:

```bash
python3 scripts/test_single_motor.py --id 1 --angle 60 --speed 10
```

Test Motor 2:

```bash
python3 scripts/test_single_motor.py --id 2 --angle 60 --speed 10
```

The motor's current multi-turn angle becomes the temporary software zero for that program run. No permanent encoder-zero change is written.

For an initial low-amplitude check:

```bash
python3 scripts/test_single_motor.py --id 1 --angle 10 --speed 5
```

## Simultaneous two-motor test

After both raw probes and both individual motion tests pass:

```bash
source ~/rmd_env/bin/activate
python3 scripts/test_dual_motor.py \
    --motor-1 1 \
    --motor-2 2 \
    --angle 60 \
    --speed 10
```

The program creates one shared CAN driver and two addressed actuator interfaces:

```python
driver = rmd.CanDriver("can0")
motor_1 = rmd.ActuatorInterface(driver, 1)
motor_2 = rmd.ActuatorInterface(driver, 2)
```

Both commands are placed on the same CAN bus back-to-back:

```python
motor_1.sendPositionAbsoluteSetpoint(target_1, speed_dps)
motor_2.sendPositionAbsoluteSetpoint(target_2, speed_dps)
```

CAN frames are serialized electrically, but the inter-command delay is negligible relative to the mechanical motion. The motors therefore begin the trajectory practically simultaneously.

## Validated result

The final run used the following software-zero positions:

| Motor | Starting absolute angle |
|---|---:|
| Motor 1 | 180.85 deg |
| Motor 2 | 89.04 deg |

Measured endpoint positions were:

| Command | Motor 1 | Motor 2 |
|---|---:|---:|
| +60 deg | +60.07 deg | +59.87 deg |
| Return to 0 deg | -0.10 deg | +0.06 deg |
| -60 deg | -60.03 deg | -60.04 deg |
| Final return to 0 deg | +0.02 deg | -0.03 deg |

The complete output is available in [`logs/successful_dual_motor_run.txt`](logs/successful_dual_motor_run.txt).

## Troubleshooting

| Symptom | Check |
|---|---|
| `can0` is missing | Confirm the USB adapter with `lsusb`; verify that the device supports SocketCAN and loads `gs_usb` |
| `RTNETLINK answers: Operation not supported` | Remove unsupported optional CAN settings; configure only the bitrate first |
| TX frame appears without RX | Power-cycle the motor and adapter; verify CAN_H, CAN_L, ground, bitrate, motor ID, and termination |
| `can state ERROR-PASSIVE` | Bring `can0` down; correct the bus before transmitting again |
| Communication works stationary but fails in motion | Inspect common ground, termination, cable routing, connectors, supply stability, and polling rate |
| `Unexpected response 0x9c`, `0x92`, or similar | Reset the bus and motors; delayed replies may remain after an earlier CAN error |
| `stopMotor()` fails | Remove motor power using the physical cutoff |
| Motor starts from a nonzero angle | Expected: the script uses the current multi-turn angle as its software zero |

A complete reset sequence is:

```bash
sudo ip link set can0 down 2>/dev/null
# Turn off both motor supplies.
# Unplug the USB-CAN adapter.
# Wait several seconds, reconnect the adapter, and power the motors.
sudo ip link set can0 type can bitrate 1000000
sudo ip link set can0 up
ip -details -statistics link show can0
```

Repeat the raw `141/241` and `142/242` communication checks before restarting Python.

## References

1. [MYACTUATOR X8-120 product page](https://www.myactuator.com/x8-120details)
2. [MYACTUATOR X-series downloads](https://www.myactuator.com/downloads-xseries)
3. [Seeed Studio: MyActuator X Series Motors Getting Started](https://wiki.seeedstudio.com/myactuator_series/)
4. [Linux kernel SocketCAN documentation](https://docs.kernel.org/networking/can.html)
5. [2b-t/myactuator_rmd SDK](https://github.com/2b-t/myactuator_rmd)
