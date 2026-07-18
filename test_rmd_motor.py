#!/usr/bin/env python3

import sys
import time

import myactuator_rmd_py as rmd


# ============================================================
# CONFIGURATION
# ============================================================

CAN_INTERFACE = "can0"

MOTOR_1_ID = 1
MOTOR_2_ID = 2

TEST_ANGLE_DEG = 60.0
MAX_SPEED_DPS = 10.0

POSITION_TOLERANCE_DEG = 0.7
MOVE_TIMEOUT_SECONDS = 20.0

# Lower communication frequency reduces CAN traffic.
POLL_PERIOD_SECONDS = 0.5
PAUSE_AT_TARGET_SECONDS = 1.0


def read_angle(motor):
    """Read the motor's multi-turn absolute angle."""

    return float(motor.getMultiTurnAngle())


def print_pair_status(
    angle_1,
    angle_2,
    zero_1,
    zero_2,
    target_1,
    target_2,
):
    relative_1 = angle_1 - zero_1
    relative_2 = angle_2 - zero_2

    error_1 = target_1 - angle_1
    error_2 = target_2 - angle_2

    print(
        f"Motor 1 | Relative: {relative_1:+8.2f} deg | "
        f"Absolute: {angle_1:+8.2f} deg | "
        f"Error: {error_1:+7.2f} deg"
    )

    print(
        f"Motor 2 | Relative: {relative_2:+8.2f} deg | "
        f"Absolute: {angle_2:+8.2f} deg | "
        f"Error: {error_2:+7.2f} deg"
    )

    print("-" * 84)


def wait_for_both_targets(
    motor_1,
    motor_2,
    target_1,
    target_2,
    zero_1,
    zero_2,
):
    """Wait until both motors reach their commanded targets."""

    deadline = time.monotonic() + MOVE_TIMEOUT_SECONDS

    while time.monotonic() < deadline:
        # Read one motor at a time so responses do not overlap.
        angle_1 = read_angle(motor_1)
        angle_2 = read_angle(motor_2)

        print_pair_status(
            angle_1=angle_1,
            angle_2=angle_2,
            zero_1=zero_1,
            zero_2=zero_2,
            target_1=target_1,
            target_2=target_2,
        )

        motor_1_reached = (
            abs(angle_1 - target_1)
            <= POSITION_TOLERANCE_DEG
        )

        motor_2_reached = (
            abs(angle_2 - target_2)
            <= POSITION_TOLERANCE_DEG
        )

        if motor_1_reached and motor_2_reached:
            return True

        time.sleep(POLL_PERIOD_SECONDS)

    return False


def show_final_status(motor, motor_name):
    """Read detailed status after the motor reaches its target."""

    status = motor.getMotorStatus2()

    print(
        f"{motor_name} final status | "
        f"Speed: {float(status.shaft_speed):+.2f} deg/s | "
        f"Current: {float(status.current):+.3f} A | "
        f"Temperature: {float(status.temperature):.1f} C"
    )


def move_both(
    motor_1,
    motor_2,
    zero_1,
    zero_2,
    relative_target,
):
    """Move both motors simultaneously to the same relative target."""

    target_1 = zero_1 + relative_target
    target_2 = zero_2 + relative_target

    print("\n" + "=" * 84)
    print(
        f"Moving both motors simultaneously to "
        f"{relative_target:+.1f} degrees"
    )
    print(f"Motor 1 absolute target: {target_1:+.2f} degrees")
    print(f"Motor 2 absolute target: {target_2:+.2f} degrees")
    print("=" * 84)

    # The two frames are sent one after the other on the same CAN bus.
    # The delay between them is very small, so motion begins nearly
    # simultaneously.
    feedback_1 = motor_1.sendPositionAbsoluteSetpoint(
        target_1,
        MAX_SPEED_DPS,
    )

    feedback_2 = motor_2.sendPositionAbsoluteSetpoint(
        target_2,
        MAX_SPEED_DPS,
    )

    print(f"Motor 1 command feedback: {feedback_1}")
    print(f"Motor 2 command feedback: {feedback_2}")

    reached = wait_for_both_targets(
        motor_1=motor_1,
        motor_2=motor_2,
        target_1=target_1,
        target_2=target_2,
        zero_1=zero_1,
        zero_2=zero_2,
    )

    if not reached:
        raise TimeoutError(
            f"One or both motors failed to reach "
            f"{relative_target:+.1f} degrees."
        )

    print(
        f"Both motors reached "
        f"{relative_target:+.1f} degrees."
    )

    # Read detailed feedback only after both reach the target.
    show_final_status(motor_1, "Motor 1")
    show_final_status(motor_2, "Motor 2")

    time.sleep(PAUSE_AT_TARGET_SECONDS)


def stop_motor_safely(motor, motor_name):
    try:
        motor.stopMotor()
        print(f"{motor_name} stopped.")
    except Exception as exc:
        print(
            f"{motor_name} stop failed: "
            f"{type(exc).__name__}: {exc}"
        )


def main():
    print(f"Opening shared CAN interface: {CAN_INTERFACE}")

    driver = rmd.CanDriver(CAN_INTERFACE)

    motor_1 = rmd.ActuatorInterface(
        driver,
        MOTOR_1_ID,
    )

    motor_2 = rmd.ActuatorInterface(
        driver,
        MOTOR_2_ID,
    )

    try:
        print("\nChecking Motor 1...")
        firmware_1 = motor_1.getVersionDate()
        zero_1 = read_angle(motor_1)

        print("Motor 1 connected")
        print(f"Motor 1 firmware: {firmware_1}")
        print(f"Motor 1 software zero: {zero_1:.2f} degrees")

        print("\nChecking Motor 2...")
        firmware_2 = motor_2.getVersionDate()
        zero_2 = read_angle(motor_2)

        print("Motor 2 connected")
        print(f"Motor 2 firmware: {firmware_2}")
        print(f"Motor 2 software zero: {zero_2:.2f} degrees")

        print("\n" + "=" * 84)
        print("Both motors will move simultaneously.")
        print("Sequence: 0 → +60 → 0 → -60 → 0")
        print(f"Maximum speed: {MAX_SPEED_DPS:.1f} degrees/second")
        print("Press Ctrl+C to request a stop.")
        print("Keep the physical 48 V cutoff accessible.")
        print("Starting in 3 seconds.")
        print("=" * 84)

        time.sleep(3)

        # Both motors move together to +60 degrees.
        move_both(
            motor_1,
            motor_2,
            zero_1,
            zero_2,
            +TEST_ANGLE_DEG,
        )

        # Both return together to software zero.
        move_both(
            motor_1,
            motor_2,
            zero_1,
            zero_2,
            0.0,
        )

        # Both motors move together to -60 degrees.
        move_both(
            motor_1,
            motor_2,
            zero_1,
            zero_2,
            -TEST_ANGLE_DEG,
        )

        # Both return together to software zero.
        move_both(
            motor_1,
            motor_2,
            zero_1,
            zero_2,
            0.0,
        )

        print("\nSimultaneous two-motor test completed successfully.")
        return 0

    except KeyboardInterrupt:
        print("\nEmergency stop requested.")
        return 130

    except Exception as exc:
        print(
            f"\nERROR: {type(exc).__name__}: {exc}"
        )
        return 1

    finally:
        print("\nStopping both motors...")

        stop_motor_safely(
            motor_1,
            "Motor 1",
        )

        stop_motor_safely(
            motor_2,
            "Motor 2",
        )


if __name__ == "__main__":
    sys.exit(main())