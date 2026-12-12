#!/usr/bin/env python3
"""Send a NavigateToPose goal to Nav2 and report the result."""

import argparse
import math
import sys
import time

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node


class NavigateToPoseClient(Node):

    def __init__(self):
        super().__init__('navigate_to_pose_client')
        self._action_client = ActionClient(
            self, NavigateToPose, 'navigate_to_pose')
        self._last_feedback_print = 0.0

    def send_goal(self, x, y, yaw):
        """Build the goal and send it; return a process exit code."""
        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = PoseStamped()
        goal_msg.pose.header.frame_id = 'map'
        goal_msg.pose.pose.position.x = x
        goal_msg.pose.pose.position.y = y
        goal_msg.pose.pose.orientation.z = math.sin(yaw / 2.0)
        goal_msg.pose.pose.orientation.w = math.cos(yaw / 2.0)

        self.get_logger().info('Waiting for the navigate_to_pose action server...')
        if not self._action_client.wait_for_server(timeout_sec=10.0):
            self.get_logger().error(
                'Action server not available. Is navigation.launch.py running?')
            return 1

        self.get_logger().info(
            f'Sending goal x={x:.2f} y={y:.2f} yaw={yaw:.2f} rad')
        send_goal_future = self._action_client.send_goal_async(
            goal_msg, feedback_callback=self.feedback_callback)
        rclpy.spin_until_future_complete(self, send_goal_future)

        goal_handle = send_goal_future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error('Goal rejected by the action server')
            return 2

        self.get_logger().info('Goal accepted')
        result_future = goal_handle.get_result_async()

        try:
            rclpy.spin_until_future_complete(self, result_future)
        except KeyboardInterrupt:
            self.get_logger().warn('Cancel requested, cancelling the goal...')
            cancel_future = goal_handle.cancel_goal_async()
            rclpy.spin_until_future_complete(self, cancel_future)
            self.get_logger().info('Goal cancelled')
            return 130

        result = result_future.result()
        if result is None:
            self.get_logger().error('No result received')
            return 2

        status = result.status
        if status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info('Result: SUCCEEDED')
            return 0
        if status == GoalStatus.STATUS_CANCELED:
            self.get_logger().info('Result: CANCELED')
            return 3
        if status == GoalStatus.STATUS_ABORTED:
            self.get_logger().error(
                'Result: ABORTED '
                f'(error_code={result.result.error_code}, '
                f'error_msg="{result.result.error_msg}")')
            return 4

        self.get_logger().error(f'Result: unexpected status {status}')
        return 2

    def feedback_callback(self, feedback_msg):
        """Print distance remaining at most twice per second."""
        now = time.monotonic()
        if now - self._last_feedback_print < 0.5:
            return
        self._last_feedback_print = now

        feedback = feedback_msg.feedback
        remaining = feedback.distance_remaining
        eta = feedback.estimated_time_remaining.sec
        self.get_logger().info(
            f'Distance remaining: {remaining:.2f} m '
            f'(recoveries: {feedback.number_of_recoveries}, ETA: {eta} s)')


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Send a Nav2 NavigateToPose goal (x y yaw in metres/radians).')
    parser.add_argument('x', type=float, help='goal x in the map frame')
    parser.add_argument('y', type=float, help='goal y in the map frame')
    parser.add_argument('yaw', type=float, help='goal yaw in radians')
    args, _ = parser.parse_known_args(argv)

    rclpy.init(args=sys.argv)
    node = NavigateToPoseClient()
    try:
        exit_code = node.send_goal(args.x, args.y, args.yaw)
    finally:
        node.destroy_node()
        rclpy.shutdown()
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
