from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    pkg = get_package_share_directory('autoemailserver')
    params = os.path.join(pkg, 'config', 'smtp.yaml')

    server = Node(
        package='autoemailserver',
        executable='auto_email_server.py',
        name='auto_email_server',
        output='screen',
        parameters=[params],
    )

    return LaunchDescription([server])
