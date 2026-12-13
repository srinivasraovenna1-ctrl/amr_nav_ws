# AMR Bot

### ROS 2 Jazzy · Gazebo Harmonic · Nav2 · SLAM Toolbox

![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy-22314E)
![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-FF6B00)
![Nav2](https://img.shields.io/badge/Nav2-navigation-1F6FEB)
![SLAM Toolbox](https://img.shields.io/badge/SLAM-Toolbox-6F42C1)

A differential-drive robot that maps the AWS RoboMaker warehouse, localizes on a saved map, and navigates it autonomously with Nav2. One launch command starts Gazebo Harmonic, the navigation stack, AMCL, and RViz.

![Warehouse SLAM mapping in RViz, fast-forward](docs/images/warehouse_mapping.gif)

*Live RViz recording of SLAM Toolbox building the warehouse map. The three-minute scripted run is shown fast-forward. Full-resolution video: [warehouse_mapping.mp4](docs/videos/warehouse_mapping.mp4).*

**One launch command:**

```bash
ros2 launch amr_bot_navigation demo.launch.py
```

Wait for the Nav2 lifecycle nodes to become active (about 20 to 30 seconds), then send a goal:

```bash
ros2 run amr_bot_navigation navigate_to_pose.py 0.0 5.5 0.0
```

## Supported

| Capability | Implementation |
|---|---|
| World | AWS RoboMaker warehouse, Gazebo Harmonic |
| Robot | Differential drive with wheel odometry |
| Sensor | 360-degree GPU 2D LiDAR, 10 Hz |
| Mapping | SLAM Toolbox online async |
| Localization | AMCL with `map_server` |
| Navigation | Nav2 planner, controller, smoother, collision monitor |
| Goal clients | Python and C++ `NavigateToPose` clients |
| Saved map | 275 x 414 cells at 0.05 m/cell |
| Visualization | RViz2, saved map, costmaps, live laser scan, TF |

## Contents

- [1. Install](#1-install)
- [2. Quick start](#2-quick-start)
- [3. Demo and screenshots](#3-demo-and-screenshots)
- [4. Mapping and saving a map](#4-mapping-and-saving-a-map)
- [5. Architecture](#5-architecture)
- [6. TF tree](#6-tf-tree)
- [7. Warehouse world notes](#7-warehouse-world-notes)
- [8. Robot and tuning](#8-robot-and-tuning)
- [9. Validation](#9-validation)
- [10. Troubleshooting](#10-troubleshooting)
- [Repository layout](#repository-layout)

## 1. Install

The workspace targets Ubuntu 24.04, ROS 2 Jazzy, and Gazebo Harmonic.

```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-ros-gz-bridge \
  ros-jazzy-xacro ros-jazzy-joint-state-publisher \
  ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox \
  ros-jazzy-rviz2 ros-jazzy-teleop-twist-keyboard
```

Build the workspace:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/amr_ws
colcon build --symlink-install
source install/setup.bash
```

Gazebo and RViz need a working X display. On this machine the GUI runs on `DISPLAY=:1`. The headless sensor path is not usable here because the Gazebo renderer cannot create an EGL screen.

## 2. Quick start

### One command

```bash
source /opt/ros/jazzy/setup.bash
source ~/amr_ws/install/setup.bash
ros2 launch amr_bot_navigation demo.launch.py
```

This starts:

- Gazebo with the `aws_warehouse` world and the AMR robot at `(0, 0, 0)`
- Nav2 with the saved warehouse map
- AMCL localization
- RViz with the Nav2 default view

### Send a goal

```bash
source /opt/ros/jazzy/setup.bash
source ~/amr_ws/install/setup.bash

# Python client: x y yaw_radians
ros2 run amr_bot_navigation navigate_to_pose.py 0.0 5.5 0.0

# C++ client: x y yaw_radians
ros2 run amr_bot_navigation navigate_to_pose 0.0 -5.0 0.0
```

The clients print distance remaining, recovery count, and the final action status. For a goal approached along +X use `yaw=0.0`; along +Y use `yaw=1.5708`; along -X use `yaw=3.1416`.

The tested goals are in open aisle space:

| Goal | Result |
|---|---|
| `(0.0, 5.5, 0.0)` | SUCCEEDED, 0 recoveries |
| `(3.3, 0.0, 0.0)` | SUCCEEDED, 0 recoveries |
| `(0.0, -5.0, 0.0)` | SUCCEEDED, 0 recoveries |

Avoid goal `(3.3, 3.8)` and its immediate surroundings. The warehouse clutter model `clutter_c_027` occupies that area.

### Launch modes

| Command | What changes |
|---|---|
| `demo.launch.py` | Saved map, AMCL, Nav2, RViz |
| `demo.launch.py slam:=true` | SLAM Toolbox instead of AMCL and the saved map |
| `demo.launch.py test_obstacle:=true` | Spawns an unmapped box at `(0.0, 3.0)` |
| `demo.launch.py rviz:=false` | Starts without RViz |
| `demo.launch.py headless:=true` | Gazebo server only; not usable on this machine |

Run Gazebo and navigation manually when you need separate terminals:

```bash
# Terminal 1
ros2 launch amr_bot_gazebo amr_gazebo.launch.py

# Terminal 2
ros2 launch amr_bot_navigation navigation.launch.py

# Terminal 3
ros2 run amr_bot_navigation navigate_to_pose.py 0.0 5.5 0.0
```

## 3. Demo and screenshots

### Gazebo warehouse

![Gazebo warehouse simulation](docs/images/gazebo_warehouse.png)

*The AWS RoboMaker warehouse with the robot in the central aisle. Shelves, clutter, buckets, the pallet jack, and warehouse walls are visible.*

### RViz navigation

![RViz saved-map navigation](docs/images/rviz_navigation.png)

*RViz with the saved warehouse map, local and global costmaps, live laser scan, robot model, and Nav2 panel.*

### Map and validation points

![Annotated warehouse map](docs/images/warehouse_map_annotated.png)

*The saved map with the start, validated goals, the unmapped test box, the scripted mapping route, and the shelf rows.*

## 4. Mapping and saving a map

The included map was built with SLAM Toolbox and a scripted central-aisle route:

```text
(0.8, 0) -> (0.8, 7) -> (0, 6) -> (0, 0)
(0.8, -7) -> (0, -6) -> (0, 0)
(3.0, 0) -> (-3.0, 0) -> (0, 0)
```

To map manually, start Gazebo, SLAM, and teleop:

```bash
# Terminal 1
ros2 launch amr_bot_gazebo amr_gazebo.launch.py

# Terminal 2
ros2 launch amr_bot_navigation slam.launch.py

# Terminal 3
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

When the map looks complete, save it:

```bash
ros2 run nav2_map_server map_saver_cli \
  -f ~/amr_ws/src/amr_bot_navigation/maps/amr_map \
  --ros-args -p save_map_timeout:=5.0
```

The included map is `275 x 414` cells at `0.05 m/cell` with origin `[-6.869, -10.350, 0]`. It covers the central aisle and the fronts of the east and west shelf rows. It is intentionally not a full-perimeter map: the shelf rows block the LiDAR at this height, so the map does not fill the unknown space behind them.

With `--symlink-install`, saving a new map needs no rebuild. Otherwise rebuild so the new map is installed.

## 5. Architecture

![System architecture](docs/images/system_architecture.png)

The stack is deliberately small and inspectable:

1. Gazebo publishes `/clock`, `/scan`, `/odom`, `/joint_states`, and TF.
2. `ros_gz_bridge` carries sensor, odometry, clock, and command topics between Gazebo and ROS.
3. In mapping mode, SLAM Toolbox publishes `map -> odom` and `/map`.
4. In navigation mode, `map_server` loads the saved map and AMCL publishes `map -> odom`.
5. Nav2 plans and controls the robot, publishing the velocity chain into Gazebo.
6. RViz visualizes the map, scan, TF, costmaps, and navigation state.

Key topics:

| Topic | Type | Direction |
|---|---|---|
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo to ROS |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | ROS to Gazebo |
| `/odom` | `nav_msgs/msg/Odometry` | Gazebo to ROS |
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo to ROS |
| `/joint_states` | `sensor_msgs/msg/JointState` | Gazebo to ROS |
| `/map` | `nav_msgs/msg/OccupancyGrid` | SLAM Toolbox or map_server |
| `/tf` | `tf2_msgs/msg/TFMessage` | ROS TF tree |

Nav2 velocity chain: `controller_server` publishes `/cmd_vel_nav`, `velocity_smoother` publishes `/cmd_vel_smoothed`, and `collision_monitor` publishes `/cmd_vel` to the Gazebo bridge.

## 6. TF tree

<img src="docs/images/tf_tree.png" alt="TF tree" width="480">

The ROS 2 frame tree is:

```text
map --(AMCL or SLAM Toolbox)--> odom --(Gazebo DiffDrive)--> base_footprint
base_footprint --(robot_state_publisher)--> base_link --> chassis
chassis --> left_wheel_link / right_wheel_link / caster_link
chassis --> laser_frame / battery_link
```

| Frame | Parent | Published by | Notes |
|---|---|---|---|
| `map` | world | — | Fixed map frame |
| `odom` | `map` | AMCL or SLAM Toolbox | Continuous odometry frame |
| `base_footprint` | `odom` | Gazebo DiffDrive | Nav2 base frame |
| `base_link` | `base_footprint` | `robot_state_publisher` | At `z=0.125 m` |
| `chassis` | `base_link` | `robot_state_publisher` | Robot body and sensor mount |
| `laser_frame` | `chassis` | `robot_state_publisher` | 2D LiDAR at `z=0.225 m` |
| `left_wheel_link`, `right_wheel_link` | `chassis` | `robot_state_publisher` | Continuous wheel joints |
| `caster_link` | `chassis` | `robot_state_publisher` | Rear caster |
| `battery_link` | `chassis` | `robot_state_publisher` | Fixed internal battery mass |

All Nav2 base-frame settings use `base_footprint`. Do not switch the navigation stack to `base_link`; the footprint and ground projection are defined around `base_footprint`.

## 7. Warehouse world notes

- World SDF: `src/amr_bot_gazebo/worlds/amr_world.sdf`; the Gazebo world name is `aws_warehouse`.
- The required AWS RoboMaker models are copied into `src/amr_bot_gazebo/models/` and exposed through `GZ_SIM_RESOURCE_PATH` by the Gazebo launch.
- The original shelf meshes are intended for camera/visual SLAM. At the 2D LiDAR height of `0.225 m`, their collision meshes are sparse, so the robot could see through the shelves.
- The copied shelf models therefore add solid collision boxes and 0.5 m-tall visual base panels. `ShelfE_01` and `ShelfD_01` use a `0.8797 x 2.6134 x 3.9183 m` collision box; `ShelfF_01` uses a `2.1019 x 18.0468 x 6.5294 m` box at `z=3.2647`. The base panels make the GPU LiDAR see the shelf footprints.
- The LiDAR remains a GPU LiDAR. The CPU `lidar` sensor type is not supported by this Gazebo Harmonic installation: `Sensor type LIDAR not supported yet. Try using a GPU LIDAR instead.`
- The warehouse also contains a `world_monitor_cam`; it is not bridged because the navigation stack does not use it.
- The unmapped test obstacle is a static `0.6 x 0.6 x 1.0 m` box at `(0.0, 3.0)`. It is not in the saved map, so Nav2 must detect and avoid it from the live scan.

## 8. Robot and tuning

| Property | Value |
|---|---|
| Chassis | `0.30 x 0.30 x 0.15 m` |
| Wheel radius | `0.05 m` |
| Wheel separation | `0.30 m` calibrated effective value |
| Physical wheel track | `0.34 m` (wheel centers at `y = +/-0.17 m`) |
| Total mass | `7.8 kg` |
| Center of mass | `(x=0.017 m, z=0.113 m)` from `base_footprint` |
| LiDAR | 360 degrees, 720 samples, `0.12` to `12 m`, `10 Hz` |
| Linear velocity limit | `0.5 m/s` |
| Angular velocity limit | `1.5 rad/s` |
| Linear acceleration limit | `0.5 m/s^2` |
| Angular acceleration limit | `1.0 rad/s^2` |
| Costmap footprint | `[[-0.15,-0.19],[0.15,-0.19],[0.15,0.19],[-0.15,0.19]]` |
| Inflation radius | `0.5 m` |
| Progress checker | `0.3 m` in `15 s` |
| AMCL initial pose | `(0, 0, 0)` |

The 1.5 kg battery is fixed inside the chassis at `x=0.08 m, z=-0.02 m`, moving the center of mass forward and preventing the backward tipping seen with the original model. The DiffDrive wheel separation is calibrated to `0.30 m` while the URDF wheel centers remain at a `0.34 m` physical track.

## 9. Validation

These results were collected in this workspace with the GUI Gazebo warehouse and one Gazebo instance.

| Feature | Evidence | Status |
|---|---|---|
| Warehouse world load | 12 AWS model types loaded; robot at origin; `/clock` publisher count 1; `/scan` at 9.99 Hz | Pass |
| Robot stability | No tipping at `0.5 m/s^2`; battery/COM fix in the model | Pass |
| Odometry vs Gazebo pose | 90-degree physical yaw `1.5526` vs odometry `1.5522`; position within about 5 mm | Pass |
| SLAM mapping and map save | `275 x 414` map at `0.05 m/cell`; origin `[-6.869,-10.350,0]`; shelf fronts included | Pass |
| Saved map + AMCL, Python client | Goal `(0.0,5.5,0.0)`: SUCCEEDED, 0 recoveries; goal `(3.3,0.0,0.0)`: SUCCEEDED, 0 recoveries | Pass |
| Saved map + AMCL, C++ client | Goal `(0.0,-5.0,0.0)` from the north end: SUCCEEDED, 0 recoveries | Pass |
| Unmapped obstacle avoidance | Box at `(0.0,3.0)` on the straight path to `(0,5.5)`; robot detoured to `x=0.845 m`; goal SUCCEEDED, 0 recoveries; box unchanged | Pass |
| SLAM navigation | `/slam_toolbox` active; AMCL absent; one `/map` publisher; `map->odom` identity; goal `(0.0,5.5)` SUCCEEDED | Pass |
| One-command demo | `demo.launch.py` starts Gazebo, Nav2, AMCL, saved map, and RViz; goal test passed | Pass |
| RViz | Nav2 default view and SLAM view opened and rendered on `DISPLAY=:1` | Pass |
| Headless Gazebo sensors | Server starts, but `libEGL` cannot create a rendering screen on this machine | Not usable here |

## 10. Troubleshooting

### Always run one Gazebo instance

Starting a second Gazebo world leaves the old `gz sim` processes alive and both worlds publish `/clock` and robot poses. Symptoms include repeated `TF_OLD_DATA` warnings, `collision_monitor` timestamp mismatch messages, and Nav2 goals that barely move.

```bash
ps -eo pid,args | grep '[g]z sim'
ros2 topic info /clock     # Publisher count should be 1
pkill -f 'gz sim'
pkill -f 'ros2 launch'
```

Start the demo again only after the process list is empty.

### Navigation goal is close to a warehouse obstacle

The test box is at `(0.0, 3.0)`, and `clutter_c_027` is near `(3.3, 3.8)`. Goals inside an inflated obstacle region can cause the controller to stop. Prefer open goals such as `(0.0, 5.5)`, `(3.3, 0.0)`, or `(0.0, -5.0)`.

### Warehouse shelves are dotted or missing in a new map

The raw AWS shelf meshes do not show a solid footprint to the low 2D LiDAR. This workspace's copied shelf models add collision boxes and visual base panels. If the models are replaced with the original assets, remap will see only shelf legs. Keep the modified models in `src/amr_bot_gazebo/models/`, rebuild, and remap.

### AMCL pose differs from odometry after a fast turn

AMCL publishes its corrected pose at a finite update rate and can lag odometry by a few tenths of a metre during fast motion. The `map->odom` transform is authoritative after the robot settles. If the global pose is clearly wrong, stop the robot and use RViz "2D Pose Estimate", or restart navigation to reset the initial pose to `(0, 0, 0)`.

### The action server is not available

If Gazebo or Nav2 exited while the launch process is still present, stop the whole launch and start it again. Do not start a second demo on top of the old one.

## Repository layout

""
amr_bot/
│
├── docs/
│   ├── images/
│   │   ├── gazebo_warehouse.png
│   │   ├── rviz_navigation.png
│   │   ├── warehouse_map_annotated.png
│   │   ├── warehouse_mapping.gif
│   │   ├── warehouse_mapping_poster.png
│   │   ├── system_architecture.png
│   │   └── tf_tree.png
│   │
│   └── videos/
│       └── warehouse_mapping.mp4
│
└── src/
    │
    ├── amr_bot_description/
    │   ├── urdf/
    │   │   ├── amr_bot.urdf.xacro
    │   │   ├── inertials.xacro
    │   │   └── materials.xacro
    │   └── launch/
    │       └── display.launch.py
    │
    ├── amr_bot_gazebo/
    │   ├── urdf/
    │   │   └── amr_bot_gazebo.urdf.xacro
    │   ├── worlds/
    │   │   └── amr_world.sdf
    │   ├── models/
    │   │   ├── aws_robomaker_warehouse_*/
    │   │   └── unmapped_box.sdf
    │   ├── config/
    │   │   └── gz_bridge.yaml
    │   └── launch/
    │       └── amr_gazebo.launch.py
    │
    └── amr_bot_navigation/
        ├── config/
        │   ├── nav2_params.yaml
        │   └── slam_toolbox_online_async.yaml
        ├── launch/
        │   ├── navigation.launch.py
        │   ├── slam.launch.py
        │   └── demo.launch.py
        ├── maps/
        │   ├── amr_map.pgm
        │   └── amr_map.yaml
        ├── rviz/
        │   └── slam.rviz
        ├── scripts/
        │   └── navigate_to_pose.py
        └── src/
            └── navigate_to_pose.cpp
""

## Scope and limitations

- This is a single-robot 2D navigation stack. It does not include multi-robot fleet coordination, frontier exploration, or 3D SLAM.
- The robot has a 2D LiDAR and wheel odometry only; there is no IMU or camera pipeline.
- The saved map covers the central aisle and shelf fronts, not the inaccessible space behind the shelves.
- The GUI renderer is required on this machine; the headless Gazebo sensor path is not usable.
