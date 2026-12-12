import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    TimerAction,
)
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    gz_pkg = get_package_share_directory('amr_bot_gazebo')
    ros_gz_sim_pkg = get_package_share_directory('ros_gz_sim')

    world_file = os.path.join(gz_pkg, 'worlds', 'amr_world.sdf')
    robot_file = os.path.join(gz_pkg, 'urdf', 'amr_bot_gazebo.urdf.xacro')
    bridge_file = os.path.join(gz_pkg, 'config', 'gz_bridge.yaml')
    test_box_file = os.path.join(gz_pkg, 'models', 'unmapped_box.sdf')
    models_path = os.path.join(gz_pkg, 'models')
    existing_resource_path = os.environ.get('GZ_SIM_RESOURCE_PATH', '')
    resource_path = models_path
    if existing_resource_path:
        resource_path = models_path + ':' + existing_resource_path

    use_sim_time = LaunchConfiguration('use_sim_time')
    spawn_test_obstacle = LaunchConfiguration('test_obstacle')
    headless = LaunchConfiguration('headless')

    robot_description = ParameterValue(
        Command([FindExecutable(name='xacro'), ' ', robot_file]),
        value_type=str,
    )

    gz_sim_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_pkg, 'launch', 'gz_sim.launch.py')),
        launch_arguments={
            'gz_args': f'-r -v 3 {world_file}',
        }.items(),
        condition=UnlessCondition(headless),
    )

    gz_sim_headless = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_pkg, 'launch', 'gz_sim.launch.py')),
        launch_arguments={
            'gz_args': f'-r -s -v 3 {world_file}',
        }.items(),
        condition=IfCondition(headless),
    )

    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': use_sim_time,
        }],
        output='screen',
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'amr_bot',
            '-topic', 'robot_description',
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.02',
        ],
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen',
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        parameters=[{
            'config_file': bridge_file,
            'use_sim_time': use_sim_time,
        }],
        output='screen',
    )

    spawn_test_box = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'unmapped_box',
            '-file', test_box_file,
            '-x', '0.0',
            '-y', '3.0',
            '-z', '0.0',
        ],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(spawn_test_obstacle),
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock.'),
        DeclareLaunchArgument(
            'test_obstacle',
            default_value='false',
            description='Spawn the unmapped box in the central aisle for obstacle testing.'),
        DeclareLaunchArgument(
            'headless',
            default_value='false',
            description='Run the Gazebo server without the GUI.'),
        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', resource_path),
        gz_sim_gui,
        gz_sim_headless,
        robot_state_publisher,
        bridge,
        TimerAction(period=2.0, actions=[spawn_robot]),
        TimerAction(period=4.0, actions=[spawn_test_box]),
    ])
