"""Import an STL/OBJ terrain with triangle-mesh collision and height colors.

load the mesh, keep the top surface, center it on the origin, color vertices by height, and
place env origins on the surface.
"""

from __future__ import annotations

import os

import numpy as np
import torch
import trimesh
from isaaclab.terrains import TerrainImporter, TerrainImporterCfg
from isaaclab.terrains.utils import color_meshes_by_height, create_prim_from_mesh
from isaaclab.utils import configclass, validate

import isaaclab.sim as sim_utils


def _extract_top_surface(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Keep the exterior top surface of a thin shell / solid terrain mesh.

    Many exported STLs are closed solids with an inverted top (downward normals) and a
    flat underside. Filtering by ``nz > 0`` then wrongly keeps the floor lid, which is a
    flat plane — feet appear to sink and height colors collapse to one shade.
    """
    if len(mesh.faces) == 0:
        return mesh

    z = mesh.vertices[:, 2]
    z_lo, z_hi = float(z.min()), float(z.max())
    if z_hi - z_lo < 1e-6:
        return mesh

    face_z = mesh.vertices[mesh.faces][:, :, 2].mean(axis=1)
    keep = face_z > (z_lo + 0.15 * (z_hi - z_lo))
    if not np.any(keep) or np.count_nonzero(keep) < 0.05 * len(mesh.faces):
        keep = face_z >= np.median(face_z)

    surface = trimesh.Trimesh(
        vertices=mesh.vertices.copy(),
        faces=mesh.faces[keep].copy(),
        process=False,
    )
    surface.remove_unreferenced_vertices()
    try:
        trimesh.repair.fix_normals(surface)
    except Exception:
        pass
    if surface.face_normals[:, 2].mean() < 0.0:
        surface.invert()
    return surface


def load_terrain_mesh(
    path: str,
    scale: float = 1.0,
    height_exaggerate: float = 1.0,
) -> trimesh.Trimesh:
    """Load a mesh file into a collision-friendly colored top surface."""
    mesh = trimesh.load(path, force="mesh")
    if not isinstance(mesh, trimesh.Trimesh):
        raise TypeError(f"Expected a triangle mesh at {path}, got {type(mesh)}")
    if scale != 1.0:
        mesh.apply_scale(scale)

    mesh = _extract_top_surface(mesh)
    mesh.vertices[:, 2] -= float(mesh.vertices[:, 2].min())
    # Env grid is centered at the origin. Shift XY so that point is the mesh center.
    center_xy = 0.5 * (mesh.bounds[0, :2] + mesh.bounds[1, :2])
    mesh.vertices[:, 0] -= float(center_xy[0])
    mesh.vertices[:, 1] -= float(center_xy[1])

    if height_exaggerate != 1.0 and height_exaggerate > 0.0:
        mesh.vertices[:, 2] *= float(height_exaggerate)

    try:
        import matplotlib.pyplot as plt

        color_map = plt.get_cmap("turbo")
    except Exception:
        color_map = "inferno"
    mesh = color_meshes_by_height([mesh], color_map=color_map)
    return mesh


def _sample_surface_z(mesh: trimesh.Trimesh, xy: np.ndarray) -> np.ndarray:
    """Raycast +Z→−Z to read terrain height at each XY (meters)."""
    z_top = float(mesh.bounds[1, 2]) + 5.0
    origins = np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), z_top)])
    directions = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(xy), 1))
    locations, index_ray, _ = mesh.ray.intersects_location(origins, directions, multiple_hits=False)
    heights = np.zeros(len(xy), dtype=np.float64)
    if len(index_ray) > 0:
        for i, loc in zip(index_ray, locations):
            heights[i] = max(heights[i], loc[2])
    return heights


def _set_triangle_mesh_collision(mesh_prim: str) -> None:
    """Author triangle-mesh collision (USD approximation token ``none``).

    This Isaac Lab skips writing the token when ``mesh_approximation_name`` is ``"none"``,
    which is exactly the triangle-mesh setting used by unitree_rl_lab.
    """
    from pxr import UsdPhysics

    from isaaclab.sim.utils.stage import get_current_stage

    prim = get_current_stage().GetPrimAtPath(mesh_prim)
    if not prim.IsValid():
        raise ValueError(f"Terrain mesh prim not found at {mesh_prim}")
    api = UsdPhysics.MeshCollisionAPI.Apply(prim)
    api.CreateApproximationAttr().Set(UsdPhysics.Tokens.none)


class MeshTerrainImporter(TerrainImporter):
    """Spawn STL/OBJ terrain via Isaac Lab mesh APIs (collision + physics material + vertex colors)."""

    cfg: "MeshTerrainImporterCfg"

    def __init__(self, cfg: "MeshTerrainImporterCfg"):
        validate(cfg)
        self.cfg = cfg
        self.device = sim_utils.SimulationContext.instance().device  # type: ignore
        self.terrain_prim_paths = []
        self.terrain_origins = None
        self.env_origins = None
        self._terrain_flat_patches = {}

        mesh_path = cfg.usd_path
        if mesh_path is None or not os.path.isfile(mesh_path):
            raise ValueError(f"Mesh terrain file not found: {mesh_path}")

        mesh = load_terrain_mesh(
            mesh_path,
            scale=cfg.mesh_scale,
            height_exaggerate=cfg.height_exaggerate,
        )
        prim_path = f"{cfg.prim_path}/terrain"
        if prim_path in self.terrain_prim_paths:
            raise ValueError(f"Terrain already exists at {prim_path}")
        self.terrain_prim_paths.append(prim_path)

        create_prim_from_mesh(
            prim_path,
            mesh,
            visual_material=None,
            physics_material=cfg.physics_material,
        )
        mesh_prim = f"{prim_path}/mesh"
        sim_utils.schemas.apply_mesh_collision_properties(
            mesh_prim,
            [sim_utils.UsdPhysicsMeshCollisionCfg(mesh_approximation_name="none")],
        )
        _set_triangle_mesh_collision(mesh_prim)

        self.configure_env_origins()
        # Grid origins use z=0; lift onto the mesh so the robot does not spawn inside hills.
        xy = self.env_origins[:, :2].detach().cpu().numpy()
        surface_z = _sample_surface_z(mesh, xy)
        self.env_origins[:, 2] = torch.as_tensor(surface_z, device=self.device, dtype=self.env_origins.dtype)
        self.set_debug_vis(cfg.debug_vis)


@configclass
class MeshTerrainImporterCfg(TerrainImporterCfg):
    """Terrain importer config that reads an STL/OBJ path from ``usd_path``."""

    class_type: type = MeshTerrainImporter
    mesh_scale: float = 1.0
    # Keep near 1.0 for realistic contact; raise only for exaggerated viz.
    height_exaggerate: float = 1.0
