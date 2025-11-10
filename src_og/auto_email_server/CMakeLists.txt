cmake_minimum_required(VERSION 3.8)
project(autoemailserver)

find_package(ament_cmake REQUIRED)
find_package(rclpy REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(geometry_msgs REQUIRED)

# ---- Interfaces ----
set(SRV_FILES
  "srv/NotifyEvent.srv"
)

rosidl_generate_interfaces(${PROJECT_NAME}
  ${SRV_FILES}
  DEPENDENCIES geometry_msgs
)

# ---- Install Python node ----
install(PROGRAMS
  scripts/auto_email_server.py
  DESTINATION lib/${PROJECT_NAME}
)

# ---- Install support files ----
install(DIRECTORY launch config srv
  DESTINATION share/${PROJECT_NAME}
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
