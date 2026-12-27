from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import SetEnvironmentVariable, IncludeLaunchDescription, ExecuteProcess, RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
import os

def generate_launch_description():
    ros_gz_sim_pkg_path = get_package_share_directory('ros_gz_sim')
    pkg_path = FindPackageShare('mobile_arm_description')
    gz_launch_path = PathJoinSubstitution([ros_gz_sim_pkg_path, 'launch', 'gz_sim.launch.py'])
    
    urdf_file = os.path.join(
        get_package_share_directory('mobile_arm_description'),
        'urdf', 'mobile_arm_description.urdf'
    )
    
    with open(urdf_file, 'r') as f:
        robot_description = f.read()

    controllers_file = os.path.join(      # ← same indentation as 'with'
        get_package_share_directory('mobile_arm_description'),
        'config', 'controllers.yaml'
    )
    world_file = os.path.join(
    get_package_share_directory('mobile_arm_description'),
    'worlds', 'mobile_arm_world.sdf'
    )

    return LaunchDescription([
        # Set resource path so Fortress finds your meshes
        SetEnvironmentVariable(
            'GZ_SIM_RESOURCE_PATH',
            PathJoinSubstitution([pkg_path, '..'])
        ),

        # Launch empty Gazebo Fortress world
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_launch_path),
            launch_arguments={
                'gz_args': '-r empty.sdf',
                'on_exit_shutdown': 'True'
                }.items(),
        ),

        # Robot state publisher
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{'robot_description': robot_description, 'use_sim_time': True}]
        ),

        # Bridge Gazebo sim time to ROS /clock (one-way, gz -> ROS)
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=['/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock'],
            output='screen'
        ),

        # Spawn robot in Fortress
        Node(
            package='ros_gz_sim',
            executable='create',
            arguments=[
                '-topic', 'robot_description',
                '-name', 'mobile_arm_description',
                '-z', '0.0'
            ],
            output='screen'
        ),

         #Controller manager
        #Node(
         #   package='controller_manager',
          #  executable='ros2_control_node',
           # parameters=[
            #    {'robot_description': robot_description},
             #   controllers_file
           # ],
            #output='screen'
       # ),

         #Start controllers after 10 seconds
        TimerAction(
            period=10.0,
            actions=[
                ExecuteProcess(
                    cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'joint_state_broadcaster'],
                    output='screen'
                ),
                ExecuteProcess(
                    cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'arm_controller'],
                    output='screen'
                ),
                
                ExecuteProcess(
                    cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'gripper_controller'],
                    output='screen'
                ),
                ExecuteProcess(
                    cmd=['ros2', 'control', 'load_controller', '--set-state', 'active', 'wheel_controller'],
                    output='screen'
                ),
            ]
        ),
    ])
