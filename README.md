<<<<<<< HEAD
# AMR Bot: ROS 2 Jazzy + Gazebo Harmonic

A differential-drive autonomous mobile robot with a 360-degree LiDAR, wheel
odometry, SLAM mapping, AMCL localization, and Nav2 navigation. The simulation
runs in the AWS RoboMaker warehouse world with Gazebo Harmonic (not Gazebo
Classic). The robot starts at `(0, 0, 0)` in the `map` frame.

## Screenshots

Gazebo warehouse simulation, with the robot in the central aisle:

![Gazebo warehouse simulation](docs/images/gazebo_warehouse.png)

RViz with the saved warehouse map, costmaps, laser scan, and Nav2 panel:

![RViz saved-map navigation](docs/images/rviz_navigation.png)

## Packages

| Package | Purpose |
|---|---|
| `amr_bot_description` | Robot URDF/Xacro, inertials, materials, RViz display launch |
| `amr_bot_gazebo` | AWS warehouse world, warehouse models, robot spawn, `ros_gz` sensor bridge, unmapped-box model |
| `amr_bot_navigation` | SLAM launch, Nav2 configuration, saved warehouse map, Python and C++ goal clients, demo launch |

## Prerequisites

- Ubuntu 24.04
- ROS 2 Jazzy
- Gazebo Harmonic and `ros_gz`
- Nav2, SLAM Toolbox, RViz2, teleop tools

If any runtime package is missing:

```bash
sudo apt install ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox \
  ros-jazzy-ros-gz ros-jazzy-teleop-twist-keyboard
```

## Build

```bash
source /opt/ros/jazzy/setup.bash
cd ~/amr_ws
colcon build --symlink-install
source install/setup.bash
```

## Quick start: one launch command

Start Gazebo with the AWS warehouse, Nav2, AMCL localization, and the saved
warehouse map:

```bash
source /opt/ros/jazzy/setup.bash
source ~/amr_ws/install/setup.bash
ros2 launch amr_bot_navigation demo.launch.py
```

Wait for the Nav2 lifecycle nodes to become active (about 20 to 30 seconds),
then send a goal from another terminal:

```bash
source /opt/ros/jazzy/setup.bash
source ~/amr_ws/install/setup.bash

# Python client: x y yaw_radians. Tested in the warehouse.
ros2 run amr_bot_navigation navigate_to_pose.py 0.0 5.5 0.0

# C++ client: x y yaw_radians. Tested in the warehouse.
ros2 run amr_bot_navigation navigate_to_pose 0.0 -5.0 0.0
```

The clients print distance remaining, recovery count, and the final action
status. The yaw is required; for a goal approached along the +X axis, use
`yaw=0.0`, along +Y use `yaw=1.5708`, and along -X use `yaw=3.1416`.

The central aisle is clear for the tested goals. Avoid goal
`(3.3, 3.8)` and its immediate surroundings: the warehouse clutter model
`clutter_c_027` occupies that area. Safe examples are `(0.0, 5.5)`,
`(3.3, 0.0)`, and `(0.0, -5.0)`.

To run without RViz, or to test SLAM or the unmapped obstacle:

```bash
ros2 launch amr_bot_navigation demo.launch.py rviz:=false
ros2 launch amr_bot_navigation demo.launch.py slam:=true
ros2 launch amr_bot_navigation demo.launch.py test_obstacle:=true
```

The test obstacle is a 0.6 x 0.6 x 1.0 m static box at `(0.0, 3.0)` in the
central aisle. It is not in the saved map, so the navigation stack must detect
and avoid it with the live LiDAR scan.

## Run each part manually

Terminal 1 - Gazebo with the warehouse:

```bash
ros2 launch amr_bot_gazebo amr_gazebo.launch.py
```

Terminal 2 - Nav2 with the saved warehouse map and AMCL:

```bash
ros2 launch amr_bot_navigation navigation.launch.py
```

Terminal 3 - send goals:

```bash
ros2 run amr_bot_navigation navigate_to_pose.py 0.0 5.5 0.0
```

Terminal 4 - optional obstacle test. Keep Gazebo running from Terminal 1 with
`test_obstacle:=true`, or spawn the saved-map obstacle with the launch argument
above.

The Gazebo launch also supports `headless:=true`. Use `rviz:=false` on the
navigation launch to disable RViz.

## Mapping and saving a new warehouse map

Run Gazebo and SLAM Toolbox, then drive the robot with teleoperation:

```bash
# Terminal 1
ros2 launch amr_bot_gazebo amr_gazebo.launch.py

# Terminal 2
ros2 launch amr_bot_navigation slam.launch.py rviz:=false

# Terminal 3
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

The included map was generated with a scripted central-aisle route:

```text
(0.8, 0) -> (0.8, 7) -> (0, 6) -> (0, 0)
(0.8, -7) -> (0, -6) -> (0, 0)
(3.0, 0) -> (-3.0, 0) -> (0, 0)
```

This covers the central free area and the fronts of the east and west shelf
rows. It is not a full perimeter map of the warehouse. When the map looks
complete, save it:

```bash
ros2 run nav2_map_server map_saver_cli \
  -f ~/amr_ws/src/amr_bot_navigation/maps/amr_map \
  --ros-args -p save_map_timeout:=5.0
```

The included map is 275 x 414 pixels at 0.05 m/pixel with origin
`[-6.869, -10.350, 0]`. The saved files are `amr_map.pgm` and `amr_map.yaml`.
With `--symlink-install`, no rebuild is needed after saving; otherwise rebuild
so the new map is installed.

## Warehouse world notes

- World SDF: `src/amr_bot_gazebo/worlds/amr_world.sdf`; world name is
  `aws_warehouse`. Gazebo pose/info topics use `/world/aws_warehouse/...`.
- The required AWS RoboMaker models are copied into
  `src/amr_bot_gazebo/models/` and exposed through `GZ_SIM_RESOURCE_PATH` by the
  Gazebo launch. The model set includes the wall, floor, lamps, shelves,
  buckets, clutter, trash can, and pallet jack.
- The original warehouse is intended for camera/visual SLAM. The shelf
  collision meshes are sparse at the 2D LiDAR height (`laser_frame` at
  `z=0.225`), so the copied shelf models have solid collision boxes matching
  their visual footprints and 0.5 m-tall visual base panels. The GPU LiDAR
  therefore sees the shelf rows and Nav2 cannot plan through them.
- The warehouse also contains a `world_monitor_cam`; it is not bridged to ROS
  because the robot navigation stack does not use it.
- The LiDAR remains a GPU LiDAR. The CPU `lidar` sensor type is not supported
  by this Gazebo Harmonic installation (`Sensor type LIDAR not supported yet`).

## Frames and topics

TF tree:

```text
map --(AMCL or SLAM Toolbox)--> odom --(Gazebo DiffDrive)--> base_footprint
base_footprint --(robot_state_publisher)--> base_link --> chassis / wheels / laser_frame
```

All Nav2 base-frame settings use `base_footprint`.

| Topic | Type | Direction |
|---|---|---|
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo to ROS |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | ROS to Gazebo |
| `/odom` | `nav_msgs/msg/Odometry` | Gazebo to ROS |
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo to ROS |
| `/joint_states` | `sensor_msgs/msg/JointState` | Gazebo to ROS |
| `/tf` | `tf2_msgs/msg/TFMessage` | Gazebo to ROS |

Nav2 velocity chain: `controller_server` publishes `/cmd_vel_nav`, then
`velocity_smoother` publishes `/cmd_vel_smoothed`, then `collision_monitor`
publishes `/cmd_vel` to the bridge.

## Robot and tuning summary

- Chassis: 0.30 x 0.30 x 0.15 m; wheel radius 0.05 m; caster at the rear.
- LiDAR: 360 degrees, 720 samples, 0.12 to 12 m, 10 Hz, at `z=0.225`.
- Total mass: 6.8 kg. A 1.5 kg battery is fixed inside the chassis at
  `x=0.08, z=-0.02`, moving the COM to `x=0.0194, z=0.122` and preventing the
  backward tipping that occurred with the original 5.3 kg model.
- DiffDrive wheel separation is set to the calibrated effective value `0.30 m`;
  the URDF wheel centers remain at `y=+/-0.17` (a 0.34 m physical track).
- Velocity limits: 0.5 m/s linear, 1.5 rad/s angular; acceleration limits:
  0.5 m/s^2 linear, 1.0 rad/s^2 angular. The Nav2 velocity smoother uses the
  same limits.
- Costmap footprint: `[[-0.15, -0.19], [0.15, -0.19], [0.15, 0.19],
  [-0.15, 0.19]]`, covering the wheel outer edges.
- Inflation radius: 0.5 m. Progress checker: 0.3 m in 15 s. These values avoid
  false "Failed to make progress" recoveries near goals and during turns.
- AMCL uses an initial pose of `(0, 0, 0)` in the map frame, so the saved map
  and Gazebo start pose agree.

## Tested status

All navigation tests below were run with the GUI Gazebo warehouse and one
Gazebo instance.

| Feature | Evidence | Status |
|---|---|---|
| Warehouse world load | 12 AWS model types loaded, robot spawned at origin, `/clock` publisher count 1, `/scan` at 9.99 Hz | Pass |
| Robot stability | No tipping at 0.5 m/s^2; COM fix verified in SDF | Pass |
| Odometry vs Gazebo pose | Old 90-degree test: physical yaw 1.5526 vs odom 1.5522; positions within about 5 mm | Pass |
| Warehouse SLAM mapping and map save | 275 x 414 map at 0.05 m/pixel, origin `[-6.869, -10.350, 0]`; shelf fronts included; `/map` loaded by map_server | Pass |
| Nav2 with saved map and AMCL, Python client | Goal `(0.0, 5.5, 0.0)`: SUCCEEDED, 0 recoveries; goal `(3.3, 0.0, 0.0)` near east shelf: SUCCEEDED, 0 recoveries | Pass |
| Nav2 with saved map and AMCL, C++ client | Goal `(0.0, -5.0, 0.0)` from the north end: SUCCEEDED, 0 recoveries | Pass |
| Unmapped-obstacle avoidance | Box at `(0.0, 3.0)` on the straight path from `(0, 0)` to `(0, 5.5)`; robot detoured to `x=0.845 m`, goal SUCCEEDED, 0 recoveries, box remained at `(0, 3)` | Pass |
| Nav2 with SLAM (`slam:=true`) | `/slam_toolbox` active, AMCL absent, `/map` publisher count 1, `map->odom` identity; goal `(0.0, 5.5)` SUCCEEDED | Pass |
| Demo launch | `demo.launch.py` starts Gazebo, Nav2, AMCL, saved map, and RViz; one-command goal test | Pass |
| RViz configs | `nav2_default_view.rviz` and `slam.rviz` opened and rendered on `DISPLAY=:1` | Pass |
| Headless Gazebo sensors | Server starts, but `libEGL` cannot create a rendering screen on this machine | Not usable here; use the GUI |

## Troubleshooting

### Always run one Gazebo instance

Starting a second Gazebo world leaves the old `gz sim` processes alive and both
worlds publish `/clock` and robot poses. Symptoms include repeated
`TF_OLD_DATA` warnings, `collision_monitor` timestamp mismatch messages, and
Nav2 goals that barely move. Check and clean up:

```bash
ps -eo pid,args | grep '[g]z sim'
ros2 topic info /clock     # Publisher count should be 1
pkill -f 'gz sim'
pkill -f 'ros2 launch'
```

Start the demo again only after the process list is empty.

### Navigation goal is close to a warehouse obstacle

The test box is at `(0.0, 3.0)`, and `clutter_c_027` is near `(3.3, 3.8)`.
Goals inside an inflated obstacle region can cause the controller to stop.
Prefer open goals such as `(0.0, 5.5)`, `(3.3, 0.0)`, or `(0.0, -5.0)`.

### Warehouse shelves are missing or dotted in a new map

The AWS shelf meshes are not intended for a low 2D LiDAR. This workspace's shelf
models include added collision boxes and visual base panels so the GPU LiDAR
sees them. If you replace those models with the original Fuel assets, remap
will see only shelf legs and the map will be incomplete. Keep the modified
models in `src/amr_bot_gazebo/models/`, rebuild, and remap.

### AMCL pose differs from odometry after a fast turn

AMCL publishes its corrected pose at a finite update rate and can lag odometry
by a few tenths of a metre during fast motion. The `map->odom` transform is
authoritative after the robot settles. If the global pose is clearly wrong,
stop the robot, then use RViz "2D Pose Estimate" or restart the navigation
launch to reset the initial pose to `(0, 0, 0)`.

### GUI

Gazebo and RViz need a working X display. On this machine the GUI runs on
`DISPLAY=:1`. The headless sensor path is not usable because the renderer cannot
create an EGL screen.

## Repository layout

```text
docs/
  images/
    gazebo_warehouse.png
    rviz_navigation.png
src/
  amr_bot_description/
    urdf/amr_bot.urdf.xacro
    urdf/inertials.xacro
    urdf/materials.xacro
    launch/display.launch.py
  amr_bot_gazebo/
    urdf/amr_bot_gazebo.urdf.xacro
    worlds/amr_world.sdf
    models/aws_robomaker_warehouse_*/
    models/unmapped_box.sdf
    config/gz_bridge.yaml
    launch/amr_gazebo.launch.py
  amr_bot_navigation/
    config/nav2_params.yaml
    config/slam_toolbox_online_async.yaml
    launch/navigation.launch.py
    launch/slam.launch.py
    launch/demo.launch.py
    maps/amr_map.pgm
    maps/amr_map.yaml
    rviz/slam.rviz
    scripts/navigate_to_pose.py
    src/navigate_to_pose.cpp
```
=======
>>>>>>> ...
