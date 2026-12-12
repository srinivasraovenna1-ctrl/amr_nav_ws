import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    navigation_pkg = get_package_share_directory('amr_bot_navigation')
    bringup_pkg = get_package_share_directory('nav2_bringup')

    default_map = os.path.join(navigation_pkg, 'maps', 'amr_map.yaml')
    default_params = os.path.join(navigation_pkg, 'config', 'nav2_params.yaml')
    rviz_config = os.path.join(
        bringup_pkg, 'rviz', 'nav2_default_view.rviz')

    map_file = LaunchConfiguration('map')
    params_file = LaunchConfiguration('params_file')
    use_sim_time = LaunchConfiguration('use_sim_time')
    slam = LaunchConfiguration('slam')
    normalized_slam = PythonExpression(
        ["'True' if '", slam, "'.lower() in ('true', '1') else 'False'"])
    autostart = LaunchConfiguration('autostart')
    use_composition = LaunchConfiguration('use_composition')
    normalized_composition = PythonExpression(
        ["'True' if '", use_composition, "'.lower() in ('true', '1') else 'False'"])
    show_rviz = LaunchConfiguration('rviz')

    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bringup_pkg, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': map_file,
            'params_file': params_file,
            'use_sim_time': use_sim_time,
            'slam': normalized_slam,
            'autostart': autostart,
            'use_composition': normalized_composition,
            'use_respawn': 'False',
        }.items(),
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(show_rviz),
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'map',
            default_value=default_map,
            description='Full path to the saved map YAML file (ignored when slam:=true).'),
        DeclareLaunchArgument(
            'params_file',
            default_value=default_params,
            description='Full path to the Nav2 parameters file.'),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use the Gazebo simulation clock.'),
        DeclareLaunchArgument(
            'slam',
            default_value='false',
            description='Run Nav2 with SLAM Toolbox instead of AMCL and a saved map.'),
        DeclareLaunchArgument(
            'autostart',
            default_value='true',
            description='Automatically bring up the Nav2 lifecycle nodes.'),
        DeclareLaunchArgument(
            'use_composition',
            default_value='false',
            description='Load the Nav2 nodes into one component container.'),
        DeclareLaunchArgument(
            'rviz',
            default_value='true',
            description='Start RViz2 with the Nav2 default view.'),
        nav2_bringup,
        rviz,
    ])
