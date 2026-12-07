from setuptools import find_packages, setup

package_name = "gps_uart_node"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools", "pyserial"],
    zip_safe=True,
    maintainer="Developer",
    maintainer_email="developer@example.com",
    description="ROS2 node for reading GPS NMEA GPGGA from UART",
    license="MIT",
    entry_points={
        "console_scripts": [
            "gps_node = gps_uart_node.gps_node:main",
        ],
    },
)
