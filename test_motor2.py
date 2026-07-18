#!/usr/bin/env python3

import time
import sys

import myactuator_rmd_py as rmd


CAN_INTERFACE = "can0"
MOTOR_ID = 2

MOVE_DEGREES = 5.0
MAX_SPEED_DPS = 10.0
POSITION_TOLERANCE_DEG = 0.4
MOVE_TIMEOUT_SECONDS = 10.0
POLL_PERIOD_SECONDS = 0.1


def wait_for_position(motor, target: float) -> bool:
    """Wait until the motor reaches the requested position."""
    deadline = time.monotonic() + MOVE_TIMEOUT_SECONDS

    while time.monotonic() < deadline:
        angle = float(motor.getMultiTurnAngle())
        status = motor.getMotorStatus2()

        print(
            f"Angle: {angle:8.2f} deg | "
            f"Speed: {float(status.shaft_speed):8.2f} deg/s | "
            f"Current: {float(status.current):8.3f} A | "
            f"Temperature: {float(status.temperature):5.1f} C"
        )

        if abs(angle - target) <= POSITION_TOLERANCE_DEG:
            return True

        time.sleep(POLL_PERIOD_SECONDS)

    return False


def main() -> int:
    print(f"Connecting to Motor {MOTOR_ID} on {CAN_INTERFACE}...")

    driver = rmd.CanDriver(CAN_INTERFACE)
    motor = rmd.ActuatorInterface(driver, MOTOR_ID)

    try:
        version = motor.getVersionDate()
        start_angle = float(motor.getMultiTurnAngle())
        target_angle = start_angle + MOVE_DEGREES

        print(f"Motor ID:       {MOTOR_ID}")
        print(f"Firmware:       {version}")
        print(f"Starting angle: {start_angle:.2f} deg")
        print(f"Target angle:   {target_angle:.2f} deg")
        print(f"Maximum speed:  {MAX_SPEED_DPS:.2f} deg/s")
        print("\nMotor will move after 3 seconds.")
        print("Press Ctrl+C to stop.")

        time.sleep(3)

        print("\nMoving forward...")
        feedback = motor.sendPositionAbsoluteSetpoint(
            target_angle,
            MAX_SPEED_DPS,
        )
        print("Command feedback:", feedback)

        if not wait_for_position(motor, target_angle):
            raise TimeoutError("Motor 2 did not reach the forward target.")

        print("\nForward target reached.")
        time.sleep(1)

        print("\nReturning to the starting position...")
        motor.sendPositionAbsoluteSetpoint(
            start_angle,
            MAX_SPEED_DPS,
        )

        if not wait_for_position(motor, start_angle):
            raise TimeoutError("Motor 2 did not return to the starting position.")

        print("\nMotor 2 returned successfully.")
        return 0

    except KeyboardInterrupt:
        print("\nEmergency stop requested.")
        return 130

    except Exception as exc:
        print(f"\nERROR: {type(exc).__name__}: {exc}")
        return 1

    finally:
        try:
            motor.stopMotor()
            print("Motor 2 stopped.")
        except Exception as exc:
            print(f"Stop command failed: {exc}")


if __name__ == "__main__":
    sys.exit(main())
