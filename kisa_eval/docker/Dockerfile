# CUDA 12.1 및 Python 3.12 기반 이미지 사용
FROM nvidia/cuda:12.1.1-devel-ubuntu22.04

# Set working directory
WORKDIR /workspace

# Set non-interactive frontend for apt
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    software-properties-common \
    curl \
    tzdata \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgtk2.0-dev \
    libgl1-mesa-glx \
    && ln -fs /usr/share/zoneinfo/Asia/Seoul /etc/localtime \
    && dpkg-reconfigure --frontend noninteractive tzdata \
    && add-apt-repository ppa:deadsnakes/ppa -y \
    && apt-get update && apt-get install -y \
    build-essential \
    python3-pip \
    python3-tk \
    python3-dev

# Install Python packages
RUN pip3 install \
    torch==2.4.0+cu121 \
    torchvision==0.19.0+cu121 \
    torchaudio==2.4.0+cu121 \
    --index-url https://download.pytorch.org/whl/cu121 && \
    pip3 install \
    pyyaml \
    tqdm \
    matplotlib \
    scipy \
    pandas \
    wandb \
    accelerate \
    einops \ 
    "opencv-python<4.11" \
    PySide2

# Default command
CMD ["/bin/bash"]