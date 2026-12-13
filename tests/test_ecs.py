"""Phase 1 tests: ECS, Transform hierarchy, Clock, EventBus, SceneIO, and 85 v6.3 assets."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.compat import V6AssetAdapter
from engine.core import (
    DEFAULT_PREFABS,
    EngineClock,
    EventBus,
    MetaComponent,
    PointCloudComponent,
    RuntimeMode,
    Transform2D,
    Transform3D,
    VoxelChunkCollider,
    VoxelMeshComponent,
    World,
    load_scene,
    save_scene,
    sync_transform_hierarchy,
)


def test_lazy_imports_no_gpu_or_window_on_core_import():
    import subprocess
    code = (
        "import sys; "
        "import engine, engine.core, engine.compat, engine.physics, engine.ui, engine.audio, engine.scripting; "
        "bad = [m for m in ('moderngl','glfw','glm','pygame','pybullet') if m in sys.modules]; "
        "assert not bad, f'Eagerly imported: {bad}'"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_ecs_10k_query_performance_and_deferred_destroy():
    world = World()
    for i in range(10_000):
        eid = world.create_entity(name=f"E{i}", tag="bulk" if i % 2 == 0 else "other")
        world.add_component(eid, Transform3D(position=(float(i), 0.0, 0.0)))
        if i % 2 == 0:
            world.add_component(eid, VoxelMeshComponent(element_id="dummy"))

    t0 = time.perf_counter()
    hits = list(world.query(Transform3D, VoxelMeshComponent))
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert len(hits) == 5_000
    assert dt_ms < 50.0  # comfortably under 5ms on typical desktop, <50ms even on slow CI

    # Measure pure query iteration on 10k Transform3D
    t1 = time.perf_counter()
    count = sum(1 for _ in world.query(Transform3D))
    dt_10k_ms = (time.perf_counter() - t1) * 1000.0
    assert count == 10_000
    assert dt_10k_ms < 15.0

    # Safe deferred destruction during iteration
    for eid, _ in world.query(Transform3D, VoxelMeshComponent):
        world.destroy_entity(eid)
    assert world.count() == 10_000
    removed = world.flush_destroyed()
    assert removed == 5_000
    assert world.count() == 5_000


def test_transform3d_parent_child_propagation_spec01_scenario():
    """Spec 01 Scenario: Altar rotates 90 deg Y and translates to (5,0,0), Flame at (0,1.5,0)."""
    world = World()
    altar = world.create_entity(name="Altar")
    altar_tr = Transform3D(position=(0.0, 0.0, 0.0))
    world.add_component(altar, altar_tr)

    flame = world.create_entity(name="Flame")
    flame_tr = Transform3D(position=(0.0, 1.5, 0.0), parent=altar)
    world.add_component(flame, flame_tr)

    altar_tr.set_rotation_euler(0.0, 90.0, 0.0, degrees=True, world=world)
    altar_tr.set_position(5.0, 0.0, 0.0, world=world)
    sync_transform_hierarchy(world)

    wpos = flame_tr.get_world_position(world)
    np.testing.assert_allclose(wpos, np.array([5.0, 1.5, 0.0], dtype=np.float32), atol=1e-5)

    wrot = flame_tr.get_world_rotation(world)
    np.testing.assert_allclose(wrot, altar_tr.rotation, atol=1e-5)


def test_transform2d_hierarchy():
    world = World()
    p = world.create_entity(name="P2D")
    world.add_component(p, Transform2D(position=(100.0, 50.0), z_index=1))
    c = world.create_entity(name="C2D")
    ctr = Transform2D(position=(25.0, 10.0), z_index=2, parent=p)
    world.add_component(c, ctr)
    wm = ctr.get_world_matrix(world)
    np.testing.assert_allclose(wm[:2, 2], np.array([125.0, 60.0], dtype=np.float32), atol=1e-5)


def test_clock_dual_mode_and_event_bus():
    rt_clock = EngineClock(mode=RuntimeMode.REALTIME_GAME, fixed_dt=1.0 / 60.0, max_substeps=5)
    # Huge dt spike is clamped to max_substeps=5 (no spiral of death)
    steps = rt_clock.step(1.0)
    assert len(steps) == 5

    vid_clock = EngineClock(mode=RuntimeMode.OFFLINE_VIDEO, fixed_dt=1.0 / 60.0, fps=24)
    total_sub = 0
    for _ in range(24):
        total_sub += len(vid_clock.step(999.0))
    assert abs(vid_clock.elapsed - 1.0) < 1e-6
    assert total_sub >= 59

    bus = EventBus()
    seen = []
    tok = bus.subscribe("hit", lambda e: seen.append(e["dmg"]))
    bus.emit("hit", dmg=10)
    bus.emit_deferred("hit", dmg=25)
    assert seen == [10]
    bus.flush()
    assert seen == [10, 25]
    bus.unsubscribe("hit", tok)
    bus.emit("hit", dmg=99)
    assert seen == [10, 25]


def test_scene_io_roundtrip_and_prefab(tmp_path: Path):
    world = World()
    altar_id = DEFAULT_PREFABS.spawn("sacred_fire_altar", world, position=(2.0, 0.0, -3.0))
    assert world.get_component(altar_id, VoxelMeshComponent) is not None
    assert world.get_component(altar_id, VoxelChunkCollider) is not None

    scene_file = tmp_path / "test_scene.vscene.json"
    save_scene(world, scene_file, scene_meta={"style_id": "epic_sacred_cosmos", "title": "Altar"})
    loaded_world, meta = load_scene(scene_file)

    assert meta["style_id"] == "epic_sacred_cosmos"
    assert loaded_world.count() == world.count()
    loaded_altar = loaded_world.find_by_name("SacredFireAltar")
    assert loaded_altar is not None
    tr = loaded_world.get_component(loaded_altar, Transform3D)
    assert tr is not None
    np.testing.assert_allclose(tr.position, np.array([2.0, 0.0, -3.0], dtype=np.float32), atol=1e-5)


def test_v6_adapter_loads_all_85_elements_and_sacred_altar():
    adapter = V6AssetAdapter()
    ids = adapter.list_element_ids()
    assert len(ids) == 85

    world = World()
    altar_id = adapter.spawn_element(world, "hd_sacred_fire_altar_voxel")
    vox = world.get_component(altar_id, VoxelMeshComponent)
    col = world.get_component(altar_id, VoxelChunkCollider)
    assert vox is not None and vox.xyz is not None and len(vox.xyz) > 0
    assert vox.isolated_voxels == 0
    assert col is not None and len(col.occupied_cells) > 0

    # Load all 85 elements cleanly
    bulk_world = World()
    for idx, eid in enumerate(ids):
        ent = adapter.spawn_element(bulk_world, eid, position=(float(idx), 0.0, 0.0), add_collider=False)
        assert bulk_world.exists(ent)
        assert (
            bulk_world.has_component(ent, VoxelMeshComponent)
            or bulk_world.has_component(ent, PointCloudComponent)
        )


def test_v6_adapter_imports_demo_timelines():
    adapter = V6AssetAdapter()
    tl_3d = adapter.load_v6_timeline(ROOT / "data" / "scene_assembly_demo.json")
    assert len(tl_3d["scenes"]) == 1
    w3d, m3d = adapter.import_v6_scene(tl_3d["scenes"][0])
    assert m3d["style_id"] == "epic_sacred_cosmos"
    assert len(list(w3d.query(PointCloudComponent))) >= 4

    tl_wg = adapter.load_v6_timeline(ROOT / "data" / "wargame_demo.json")
    assert len(tl_wg["scenes"]) >= 1
    wwg, _ = adapter.import_v6_scene(tl_wg["scenes"][0])
    assert wwg.find_by_name("WargameBoard") is not None
