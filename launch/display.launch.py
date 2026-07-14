import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch_ros.actions import Node

def generate_launch_description():

    pkg_path = get_package_share_directory('mobile_arm_description')
    urdf_file = os.path.join(pkg_path, 'urdf', 'mobile_arm_description.urdf')
    rviz_file = os.path.join(pkg_path, 'config', 'mobile_arm.rviz')

    with open(urdf_file, 'r') as f:
        robot_description = f.read()

    return LaunchDescription([

        # mirrors <arg name="model"/>
        DeclareLaunchArgument(
            name='model',
            default_value=urdf_file,
            description='Path to the URDF file'
        ),

        # mirrors <param name="robot_description" textfile="..."/>
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_description
            }]
        ),

        # mirrors <node name="joint_state_publisher_gui" .../>
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            name='joint_state_publisher_gui',
            output='screen'
        ),

        # mirrors <node name="rviz" ... args="-d ...rviz"/>
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_file]
        ),
    ])
