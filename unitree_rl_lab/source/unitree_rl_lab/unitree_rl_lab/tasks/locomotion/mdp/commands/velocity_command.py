from __future__ import annotations

import torch
from dataclasses import MISSING

import isaaclab.utils.math as math_utils
from isaaclab.envs.mdp import UniformVelocityCommandCfg
from isaaclab.envs.mdp.commands.velocity_command import UniformVelocityCommand
from isaaclab.utils import configclass


@configclass
class UniformLevelVelocityCommandCfg(UniformVelocityCommandCfg):
    limit_ranges: UniformVelocityCommandCfg.Ranges = MISSING


class PlayForwardVelocityCommand(UniformVelocityCommand):
    """Fixed forward command with a heading-smoothed goal arrow.

    The blue current-velocity arrow is hidden: near-zero speed makes its direction
    jump. The green goal arrow follows base yaw through a slow low-pass filter.
    """

    def _debug_vis_callback(self, event):
        if not self.robot.is_initialized:
            return
        base_pos_w = self.robot.data.root_pos_w.torch.clone()
        offset = self.cfg.marker_pos_offset
        base_pos_w[:, 0] += offset[0]
        base_pos_w[:, 1] += offset[1]
        base_pos_w[:, 2] += offset[2]

        _, _, yaw = math_utils.euler_xyz_from_quat(self.robot.data.root_quat_w.torch)
        if not hasattr(self, "_arrow_yaw"):
            self._arrow_yaw = yaw.clone()
        delta = math_utils.wrap_to_pi(yaw - self._arrow_yaw)
        self._arrow_yaw = math_utils.wrap_to_pi(self._arrow_yaw + 0.02 * delta)

        speed = torch.linalg.norm(self.command[:, :2], dim=1).clamp(min=0.05)
        default_scale = self.goal_vel_visualizer.cfg.markers["arrow"].scale
        arrow_scale = torch.tensor(default_scale, device=self.device).repeat(self.num_envs, 1)
        arrow_scale[:, 0] *= speed * 3.0
        zeros = torch.zeros_like(self._arrow_yaw)
        arrow_quat = math_utils.quat_from_euler_xyz(zeros, zeros, self._arrow_yaw)

        self.goal_vel_visualizer.visualize(
            base_pos_w, arrow_quat, arrow_scale, environment_ids=self._env.scene._ALL_INDICES
        )
        self.current_vel_visualizer.set_visibility(False)
