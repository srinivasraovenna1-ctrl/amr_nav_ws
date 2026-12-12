cmake_minimum_required(VERSION 3.8)
project(amr_bot_navigation)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(nav2_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

add_executable(navigate_to_pose src/navigate_to_pose.cpp)
ament_target_dependencies(
  navigate_to_pose
  rclcpp
  rclcpp_action
  nav2_msgs
  geometry_msgs
)

install(
  TARGETS navigate_to_pose
  DESTINATION lib/${PROJECT_NAME}
)

install(
  PROGRAMS scripts/navigate_to_pose.py
  DESTINATION lib/${PROJECT_NAME}
)

install(
  DIRECTORY config launch maps rviz
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
