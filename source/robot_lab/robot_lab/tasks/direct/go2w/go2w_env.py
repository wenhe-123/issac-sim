"""Direct Go2W locomotion env (go2_gym recipe + wheel velocity actions)."""

from __future__ import annotations

import gymnasium as gym
import torch
import warp as wp

from isaaclab.envs import DirectRLEnv
from isaaclab.utils import index_fill_

from .go2w_env_cfg import Go2WEnvCfg


class Go2WEnv(DirectRLEnv):
    cfg: Go2WEnvCfg

    def __init__(self, cfg: Go2WEnvCfg, render_mode: str | None = None, **kwargs):
        super().__init__(cfg, render_mode, **kwargs)

        self._robot = self.scene["robot"]
        self._contact_sensor = self.scene["contact_sensor"]
        self._terrain = self.scene["terrain"]

        self._leg_ids, _ = self._robot.find_joints([".*_hip_joint", ".*_thigh_joint", ".*_calf_joint"])
        self._wheel_ids, _ = self._robot.find_joints([".*_foot_joint"])

        action_dim = gym.spaces.flatdim(self.single_action_space)
        self._actions = torch.zeros(self.num_envs, action_dim, device=self.device)
        self._previous_actions = torch.zeros(self.num_envs, action_dim, device=self.device)
        self._commands = torch.zeros(self.num_envs, 3, device=self.device)
        self._joint_pos_target = torch.zeros_like(self._robot.data.default_joint_pos.torch)
        self._joint_vel_target = torch.zeros_like(self._robot.data.default_joint_vel.torch)

        self._error_xy_sum = torch.zeros(self.num_envs, device=self.device)
        self._error_yaw_sum = torch.zeros(self.num_envs, device=self.device)
        self._step_count = torch.zeros(self.num_envs, device=self.device)

        self._episode_sums = {
            key: torch.zeros(self.num_envs, dtype=torch.float, device=self.device)
            for key in [
                "track_lin_vel_xy_exp",
                "track_ang_vel_z_exp",
                "lin_vel_z_l2",
                "ang_vel_xy_l2",
                "dof_torques_l2",
                "dof_acc_l2",
                "action_rate_l2",
                "feet_air_time",
                "undesired_contacts",
                "dof_pos_limits",
            ]
        }

        self._base_id, _ = self._contact_sensor.find_sensors("base")
        # Wheels contact through the foot links; keep air-time hook for logging compatibility.
        self._feet_ids, _ = self._contact_sensor.find_sensors(".*foot")
        self._undesired_contact_body_ids, _ = self._contact_sensor.find_sensors(".*(thigh|calf)")

        self._commands_scale = torch.tensor(
            [self.cfg.lin_vel_obs_scale, self.cfg.lin_vel_obs_scale, self.cfg.ang_vel_obs_scale],
            device=self.device,
            dtype=torch.float,
        )

    def _pre_physics_step(self, actions: torch.Tensor):
        self._actions = actions.clone()
        # Action layout matches articulation joint order (16 DoF).
        self._joint_pos_target = self._robot.data.default_joint_pos.torch.clone()
        self._joint_vel_target = torch.zeros_like(self._joint_pos_target)
        self._joint_pos_target[:, self._leg_ids] = (
            self._robot.data.default_joint_pos.torch[:, self._leg_ids]
            + self.cfg.action_scale * self._actions[:, self._leg_ids]
        )
        self._joint_vel_target[:, self._wheel_ids] = self.cfg.wheel_action_scale * self._actions[:, self._wheel_ids]

    def _apply_action(self):
        self._robot.actuators.target_command.set_position_index(value=self._joint_pos_target)
        self._robot.actuators.target_command.set_velocity_index(value=self._joint_vel_target)

    def _get_observations(self) -> dict:
        self._previous_actions = self._actions.clone()
        joint_pos = self._robot.data.joint_pos.torch
        default_pos = self._robot.data.default_joint_pos.torch
        leg_pos = (joint_pos[:, self._leg_ids] - default_pos[:, self._leg_ids]) * self.cfg.dof_pos_obs_scale
        obs = torch.cat(
            (
                self._robot.data.root_lin_vel_b.torch * self.cfg.lin_vel_obs_scale,
                self._robot.data.root_ang_vel_b.torch * self.cfg.ang_vel_obs_scale,
                self._robot.data.projected_gravity_b.torch,
                self._commands * self._commands_scale,
                leg_pos,
                self._robot.data.joint_vel.torch * self.cfg.dof_vel_obs_scale,
                self._actions,
            ),
            dim=-1,
        )
        return {"policy": obs}

    def _get_rewards(self) -> torch.Tensor:
        lin_vel_error = torch.sum(
            torch.square(self._commands[:, :2] - self._robot.data.root_lin_vel_b.torch[:, :2]), dim=1
        )
        lin_vel_error_mapped = torch.exp(-lin_vel_error / self.cfg.tracking_sigma)
        yaw_rate_error = torch.square(self._commands[:, 2] - self._robot.data.root_ang_vel_b.torch[:, 2])
        yaw_rate_error_mapped = torch.exp(-yaw_rate_error / self.cfg.tracking_sigma)
        z_vel_error = torch.square(self._robot.data.root_lin_vel_b.torch[:, 2])
        ang_vel_error = torch.sum(torch.square(self._robot.data.root_ang_vel_b.torch[:, :2]), dim=1)
        joint_torques = torch.sum(torch.square(self._robot.actuators.applied_effort.torch), dim=1)
        joint_accel = torch.sum(torch.square(self._robot.data.joint_acc.torch), dim=1)
        action_rate = torch.sum(torch.square(self._actions - self._previous_actions), dim=1)

        first_contact = self._contact_sensor.compute_first_contact(self.step_dt).torch[:, self._feet_ids]
        last_air_time = self._contact_sensor.data.last_air_time.torch[:, self._feet_ids]
        air_time = torch.sum((last_air_time - 0.5) * first_contact, dim=1) * (
            torch.linalg.norm(self._commands[:, :2], dim=1) > 0.1
        )

        net_contact_forces = self._contact_sensor.data.net_normal_forces_w_history.torch
        is_contact = (
            torch.max(torch.linalg.norm(net_contact_forces[:, :, self._undesired_contact_body_ids], dim=-1), dim=1)[0]
            > 1.0
        )
        contacts = torch.sum(is_contact, dim=1)

        soft_limits = self._robot.data.soft_joint_pos_limits.torch
        joint_pos = self._robot.data.joint_pos.torch
        # Continuous wheel joints are unbounded; only penalize leg limits.
        leg_pos = joint_pos[:, self._leg_ids]
        leg_limits = soft_limits[:, self._leg_ids]
        out_of_limits = -(leg_pos - leg_limits[:, :, 0]).clip(max=0.0)
        out_of_limits += (leg_pos - leg_limits[:, :, 1]).clip(min=0.0)
        dof_pos_limits = torch.sum(out_of_limits, dim=1)

        rewards = {
            "track_lin_vel_xy_exp": lin_vel_error_mapped * self.cfg.lin_vel_reward_scale * self.step_dt,
            "track_ang_vel_z_exp": yaw_rate_error_mapped * self.cfg.yaw_rate_reward_scale * self.step_dt,
            "lin_vel_z_l2": z_vel_error * self.cfg.z_vel_reward_scale * self.step_dt,
            "ang_vel_xy_l2": ang_vel_error * self.cfg.ang_vel_reward_scale * self.step_dt,
            "dof_torques_l2": joint_torques * self.cfg.joint_torque_reward_scale * self.step_dt,
            "dof_acc_l2": joint_accel * self.cfg.joint_accel_reward_scale * self.step_dt,
            "action_rate_l2": action_rate * self.cfg.action_rate_reward_scale * self.step_dt,
            "feet_air_time": air_time * self.cfg.feet_air_time_reward_scale * self.step_dt,
            "undesired_contacts": contacts * self.cfg.undesired_contact_reward_scale * self.step_dt,
            "dof_pos_limits": dof_pos_limits * self.cfg.dof_pos_limits_reward_scale * self.step_dt,
        }
        reward = torch.sum(torch.stack(list(rewards.values())), dim=0)
        if self.cfg.only_positive_rewards:
            reward = torch.clamp(reward, min=0.0)

        error_xy = torch.linalg.norm(self._commands[:, :2] - self._robot.data.root_lin_vel_b.torch[:, :2], dim=-1)
        error_yaw = torch.abs(self._commands[:, 2] - self._robot.data.root_ang_vel_b.torch[:, 2])
        self._error_xy_sum += error_xy
        self._error_yaw_sum += error_yaw
        self._step_count += 1.0

        for key, value in rewards.items():
            self._episode_sums[key] += value
        return reward

    def _get_dones(self) -> tuple[torch.Tensor, torch.Tensor]:
        time_out = self.episode_length_buf >= self.max_episode_length - 1
        net_contact_forces = self._contact_sensor.data.net_normal_forces_w_history.torch
        died = torch.any(
            torch.max(torch.linalg.norm(net_contact_forces[:, :, self._base_id], dim=-1), dim=1)[0] > 1.0, dim=1
        )
        return died, time_out

    def _reset_idx(self, env_ids: torch.Tensor | None):
        if env_ids is None or len(env_ids) == self.num_envs:
            env_ids = wp.to_torch(self._robot._ALL_INDICES)
        self._robot.reset(env_ids)
        super()._reset_idx(env_ids)
        if len(env_ids) == self.num_envs:
            self.episode_length_buf[:] = torch.randint_like(self.episode_length_buf, high=int(self.max_episode_length))
        index_fill_(self._actions, env_ids, 0.0)
        index_fill_(self._previous_actions, env_ids, 0.0)
        self._commands[env_ids] = torch.zeros_like(self._commands[env_ids]).uniform_(-1.0, 1.0)

        joint_pos = self._robot.data.default_joint_pos.torch[env_ids]
        joint_vel = self._robot.data.default_joint_vel.torch[env_ids]
        default_root_pose = self._robot.data.default_root_pose.torch[env_ids]
        default_root_vel = self._robot.data.default_root_vel.torch[env_ids]
        # Plant near the Go2W default standing height (cfg init z=0.45).
        origins = self._terrain.env_origins[env_ids]
        default_root_pose[:, 0] = origins[:, 0]
        default_root_pose[:, 1] = origins[:, 1]
        default_root_pose[:, 2] = origins[:, 2] + 0.40
        self._robot.write_root_pose_to_sim_index(root_pose=default_root_pose, env_ids=env_ids)
        self._robot.write_root_velocity_to_sim_index(root_velocity=default_root_vel, env_ids=env_ids)
        self._robot.write_joint_position_to_sim_index(position=joint_pos, env_ids=env_ids)
        self._robot.write_joint_velocity_to_sim_index(velocity=joint_vel, env_ids=env_ids)

        extras = dict()
        for key in self._episode_sums.keys():
            episodic_sum_avg = torch.mean(self._episode_sums[key][env_ids])
            extras["Episode_Reward/" + key] = episodic_sum_avg / self.max_episode_length_s
            index_fill_(self._episode_sums[key], env_ids, 0.0)
        self.extras["log"] = dict()
        self.extras["log"].update(extras)

        extras = dict()
        extras["Episode_Termination/base_contact"] = torch.count_nonzero(self.reset_terminated[env_ids]).item()
        extras["Episode_Termination/time_out"] = torch.count_nonzero(self.reset_time_outs[env_ids]).item()
        denom = self._step_count[env_ids].clamp_min(1.0)
        mean_error_xy = self._error_xy_sum[env_ids] / denom
        mean_error_yaw = self._error_yaw_sum[env_ids] / denom
        extras["Metrics/error_vel_xy"] = mean_error_xy.mean().item()
        extras["Metrics/error_vel_yaw"] = mean_error_yaw.mean().item()
        extras["Metrics/success_rate"] = (
            (
                (mean_error_xy < self.cfg.vel_xy_success_threshold)
                & (mean_error_yaw < self.cfg.vel_yaw_success_threshold)
            )
            .float()
            .mean()
            .item()
        )
        index_fill_(self._error_xy_sum, env_ids, 0.0)
        index_fill_(self._error_yaw_sum, env_ids, 0.0)
        index_fill_(self._step_count, env_ids, 0.0)
        self.extras["log"].update(extras)
