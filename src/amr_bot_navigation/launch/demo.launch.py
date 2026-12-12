import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    gazebo_pkg = get_package_share_directory('amr_bot_gazebo')
    navigation_pkg = get_package_share_directory('amr_bot_navigation')

    use_sim_time = LaunchConfiguration('use_sim_time')
    slam = LaunchConfiguration('slam')
    test_obstacle = LaunchConfiguration('test_obstacle')
    headless = LaunchConfiguration('headless')
    rviz = LaunchConfiguration('rviz')

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_pkg, 'launch', 'amr_gazebo.launch.py')),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'test_obstacle': test_obstacle,
            'headless': headless,
        }.items(),
    )

    navigation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(navigation_pkg, 'launch', 'navigation.launch.py')),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'slam': slam,
            'rviz': rviz,
        }.items(),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock.'),
        DeclareLaunchArgument(
            'slam',
            default_value='false',
            description='Use SLAM Toolbox instead of the saved map and AMCL.'),
        DeclareLaunchArgument(
            'test_obstacle',
            default_value='false',
            description='Spawn the unmapped box at (0.0, 3.0) for avoidance testing.'),
        DeclareLaunchArgument(
            'headless',
            default_value='false',
            description='Run Gazebo without the GUI.'),
        DeclareLaunchArgument(
            'rviz',
            default_value='true',
            description='Start RViz2.'),
        gazebo,
        TimerAction(period=6.0, actions=[navigation]),
    ])
