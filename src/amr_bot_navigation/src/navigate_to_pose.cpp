#include <chrono>
#include <cmath>
#include <cstdlib>
#include <memory>
#include <string>

#include "nav2_msgs/action/navigate_to_pose.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_action/rclcpp_action.hpp"

using NavigateToPose = nav2_msgs::action::NavigateToPose;
using GoalHandleNavigateToPose =
  rclcpp_action::ClientGoalHandle<NavigateToPose>;

class NavigateToPoseClient : public rclcpp::Node
{
public:
  NavigateToPoseClient()
  : Node("navigate_to_pose_client_cpp")
  {
    client_ = rclcpp_action::create_client<NavigateToPose>(
      this, "navigate_to_pose");
  }

  int send_goal(double x, double y, double yaw)
  {
    if (!client_->wait_for_action_server(std::chrono::seconds(10))) {
      RCLCPP_ERROR(
        get_logger(),
        "Action server not available. Is navigation.launch.py running?");
      return 1;
    }

    NavigateToPose::Goal goal;
    goal.pose.header.frame_id = "map";
    goal.pose.pose.position.x = x;
    goal.pose.pose.position.y = y;
    goal.pose.pose.position.z = 0.0;
    goal.pose.pose.orientation.z = std::sin(yaw / 2.0);
    goal.pose.pose.orientation.w = std::cos(yaw / 2.0);

    RCLCPP_INFO(
      get_logger(), "Sending goal x=%.2f y=%.2f yaw=%.2f rad", x, y, yaw);

    rclcpp_action::Client<NavigateToPose>::SendGoalOptions options;
    options.feedback_callback =
      [this](
      GoalHandleNavigateToPose::SharedPtr,
      const std::shared_ptr<const NavigateToPose::Feedback> feedback) {
        const auto now = std::chrono::steady_clock::now();
        if (now - last_feedback_ < std::chrono::milliseconds(500)) {
          return;
        }
        last_feedback_ = now;
        RCLCPP_INFO(
          get_logger(),
          "Distance remaining: %.2f m (recoveries: %d, ETA: %d s)",
          feedback->distance_remaining,
          feedback->number_of_recoveries,
          feedback->estimated_time_remaining.sec);
      };
    options.result_callback =
      [this](const GoalHandleNavigateToPose::WrappedResult & result) {
        if (result.code == rclcpp_action::ResultCode::ABORTED) {
          RCLCPP_ERROR(
            get_logger(), "Result: ABORTED (error_code=%u, error_msg=\"%s\")",
            result.result->error_code, result.result->error_msg.c_str());
        }
      };

    auto goal_future = client_->async_send_goal(goal, options);
    if (rclcpp::spin_until_future_complete(shared_from_this(), goal_future) !=
      rclcpp::FutureReturnCode::SUCCESS)
    {
      RCLCPP_ERROR(get_logger(), "Interrupted while waiting for the goal response");
      return 2;
    }

    auto goal_handle = goal_future.get();
    if (!goal_handle) {
      RCLCPP_ERROR(get_logger(), "Goal rejected by the action server");
      return 2;
    }
    RCLCPP_INFO(get_logger(), "Goal accepted");

    auto result_future = client_->async_get_result(goal_handle);
    const auto spin_result =
      rclcpp::spin_until_future_complete(shared_from_this(), result_future);

    if (spin_result != rclcpp::FutureReturnCode::SUCCESS) {
      RCLCPP_WARN(get_logger(), "Cancel requested, cancelling the goal...");
      auto cancel_future = client_->async_cancel_goal(goal_handle);
      rclcpp::spin_until_future_complete(
        shared_from_this(), cancel_future, std::chrono::seconds(2));
      RCLCPP_INFO(get_logger(), "Goal cancelled");
      return 130;
    }

    const auto result = result_future.get();
    switch (result.code) {
      case rclcpp_action::ResultCode::SUCCEEDED:
        RCLCPP_INFO(get_logger(), "Result: SUCCEEDED");
        return 0;
      case rclcpp_action::ResultCode::CANCELED:
        RCLCPP_INFO(get_logger(), "Result: CANCELED");
        return 3;
      case rclcpp_action::ResultCode::ABORTED:
        return 4;
      default:
        RCLCPP_ERROR(get_logger(), "Result: unexpected status");
        return 2;
    }
  }

private:
  rclcpp_action::Client<NavigateToPose>::SharedPtr client_;
  std::chrono::steady_clock::time_point last_feedback_ =
    std::chrono::steady_clock::now() - std::chrono::seconds(1);
};

int main(int argc, char ** argv)
{
  if (argc < 4) {
    std::fprintf(
      stderr, "Usage: %s <x> <y> <yaw_radians>\n", argv[0]);
    return 2;
  }

  const double x = std::atof(argv[1]);
  const double y = std::atof(argv[2]);
  const double yaw = std::atof(argv[3]);

  rclcpp::init(argc, argv);
  auto node = std::make_shared<NavigateToPoseClient>();
  const int exit_code = node->send_goal(x, y, yaw);
  rclcpp::shutdown();
  return exit_code;
}
