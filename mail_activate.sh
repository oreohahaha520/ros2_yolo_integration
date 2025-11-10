#!/usr/bin/env bash
set -e

PORT_MAPPING=""
if [ "$1" = "--port" ] && [ -n "$2" ] && [ -n "$3" ]; then
    PORT_MAPPING="-p $2:$3"
    shift 3
fi

ARCH=$(uname -m)
OS=$(uname -s)

if [ "$ARCH" = "aarch64" ]; then
    echo "Detected architecture: arm64 (Jetson)"
    docker run -it --rm \
        --network compose_my_bridge_network \
        $PORT_MAPPING \
        --runtime=nvidia \
        --env-file .env \
        -v "$(pwd)/src:/workspace/src" \
        registry.screamtrumpet.csie.ncku.edu.tw/screamlab/ros2_yolo_opencv_image:latest \
        /bin/bash
else
    echo "Detected architecture: $ARCH on $OS"
    docker run -it --rm \
        --network compose_my_bridge_network \
        $PORT_MAPPING \
        --env-file .env \
        -v "$(pwd)/src:/workspace/src" \
        registry.screamtrumpet.csie.ncku.edu.tw/screamlab/ros2_yolo_opencv_image:latest  \
        /bin/bash
fi


