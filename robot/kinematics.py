"""
kinematics.py
=============
Simplified forward/inverse kinematics for a Dobot Magician-class 4-DOF
SCARA arm (base rotation J1, shoulder J2, elbow J3, end-effector rotation
R). This is intentionally a planar 2-link model with a rotating base,
which is what the Magician's real geometry approximates — it is not a
full DH-parameter solver, but it is enough to convert between joint
angles and Cartesian coordinates for jogging, display, and simulation
purposes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from utils.constants import MOTION_LIMITS
from utils.helpers import clamp

# Link lengths in mm, approximating a Dobot Magician's upper/forearm.
LINK_1_LENGTH_MM: float = 135.0  # Shoulder -> elbow
LINK_2_LENGTH_MM: float = 160.0  # Elbow -> wrist / end effector
BASE_HEIGHT_MM: float = 80.0     # Base -> shoulder joint height offset


@dataclass(frozen=True)
class JointAngles:
    j1_base: float
    j2_shoulder: float
    j3_elbow: float
    j4_rotation: float


@dataclass(frozen=True)
class CartesianPoint:
    x: float
    y: float
    z: float
    r: float


class KinematicsError(ValueError):
    """Raised when a requested pose is outside the arm's reachable workspace."""


def forward_kinematics(joints: JointAngles) -> CartesianPoint:
    """Convert joint angles (degrees) to a Cartesian end-effector pose (mm)."""
    j1 = math.radians(joints.j1_base)
    j2 = math.radians(joints.j2_shoulder)
    j3 = math.radians(joints.j3_elbow)

    # Planar reach in the base-rotated plane.
    planar_reach = (
        LINK_1_LENGTH_MM * math.cos(j2) + LINK_2_LENGTH_MM * math.cos(j2 + j3)
    )
    z = BASE_HEIGHT_MM + (
        LINK_1_LENGTH_MM * math.sin(j2) + LINK_2_LENGTH_MM * math.sin(j2 + j3)
    )

    x = planar_reach * math.cos(j1)
    y = planar_reach * math.sin(j1)

    return CartesianPoint(x=x, y=y, z=z, r=joints.j4_rotation)


def inverse_kinematics(point: CartesianPoint) -> JointAngles:
    """
    Convert a Cartesian pose (mm) to joint angles (degrees) using a standard
    two-link planar IK solution with an elbow-up configuration.
    """
    x, y, z = point.x, point.y, point.z

    j1 = math.degrees(math.atan2(y, x))

    planar_reach = math.hypot(x, y)
    height = z - BASE_HEIGHT_MM

    reach_distance = math.hypot(planar_reach, height)
    max_reach = LINK_1_LENGTH_MM + LINK_2_LENGTH_MM
    min_reach = abs(LINK_1_LENGTH_MM - LINK_2_LENGTH_MM)

    if reach_distance > max_reach or reach_distance < min_reach:
        raise KinematicsError(
            f"Target point ({x:.1f}, {y:.1f}, {z:.1f}) is outside the arm's "
            f"reachable workspace (reach={reach_distance:.1f}mm, "
            f"limits=[{min_reach:.1f}, {max_reach:.1f}]mm)."
        )

    # Law of cosines for the elbow angle.
    cos_j3 = (
        reach_distance ** 2 - LINK_1_LENGTH_MM ** 2 - LINK_2_LENGTH_MM ** 2
    ) / (2 * LINK_1_LENGTH_MM * LINK_2_LENGTH_MM)
    cos_j3 = clamp(cos_j3, -1.0, 1.0)
    j3 = math.degrees(math.acos(cos_j3))

    angle_to_target = math.atan2(height, planar_reach)
    cos_alpha = (
        LINK_1_LENGTH_MM ** 2 + reach_distance ** 2 - LINK_2_LENGTH_MM ** 2
    ) / (2 * LINK_1_LENGTH_MM * reach_distance)
    cos_alpha = clamp(cos_alpha, -1.0, 1.0)
    alpha = math.acos(cos_alpha)

    j2 = math.degrees(angle_to_target + alpha)

    return JointAngles(
        j1_base=clamp(j1, MOTION_LIMITS.joint_min_deg, MOTION_LIMITS.joint_max_deg),
        j2_shoulder=clamp(j2, MOTION_LIMITS.joint_min_deg, MOTION_LIMITS.joint_max_deg),
        j3_elbow=clamp(-j3, MOTION_LIMITS.joint_min_deg, MOTION_LIMITS.joint_max_deg),
        j4_rotation=clamp(point.r, MOTION_LIMITS.rotation_min_deg, MOTION_LIMITS.rotation_max_deg),
    )


def is_within_workspace(point: CartesianPoint) -> bool:
    """Quick reachability check without raising, used for jog-limit UI feedback."""
    try:
        inverse_kinematics(point)
        return True
    except KinematicsError:
        return False


def clamp_to_workspace(point: CartesianPoint) -> CartesianPoint:
    """Clamp a Cartesian point into the configured MOTION_LIMITS bounding box."""
    return CartesianPoint(
        x=clamp(point.x, MOTION_LIMITS.x_min, MOTION_LIMITS.x_max),
        y=clamp(point.y, MOTION_LIMITS.y_min, MOTION_LIMITS.y_max),
        z=clamp(point.z, MOTION_LIMITS.z_min, MOTION_LIMITS.z_max),
        r=clamp(point.r, MOTION_LIMITS.r_min, MOTION_LIMITS.r_max),
    )
