# Description: Makefile for FS_AICAM with MacOS
# Compiler and flags
CC = /usr/bin/g++
# CC = clang++

CFLAGS = -std=c++17 -g $(INCLUDE_DIRS) $(OPENCV_CFLAGS)

LDFLAGS = $(OPENCV_LIBS) $(LIBS)
LDFLAGS += -Wl,-rpath,/usr/local/lib -Wl,-rpath,/opt/homebrew/lib

FRAMEWORKS = -framework Foundation -framework CoreFoundation
LDFLAGS += $(FRAMEWORKS)
LDFLAGS += -ObjC

# OpenCV settings
OPENCV_CFLAGS = $(shell pkg-config opencv4 --cflags)
OPENCV_LIBS = $(shell pkg-config opencv4 --libs)

# Directories
SRC_DIR 	= .
BUILD_DIR 	= solution/build
BIN_DIR 	= solution/bin
ONNX_DIR	= $(SRC_DIR)/solution/FS_ONNX_Runtime

INCLUDE_DIRS = \
	-I$(SRC_DIR)/solution/FS_AICAM \
	-I$(SRC_DIR)/solution/FS_AICAM/core \
    -I$(SRC_DIR)/solution/simulator \
	-I$(ONNX_DIR)/include \
	-I/opt/homebrew/opt/onnxruntime/include/onnxruntime \


LIBS = \
    -L/opt/homebrew/lib \
    -lcjson \
    -linih \
    -L/opt/homebrew/opt/onnxruntime/lib \
    -lonnxruntime

# Target executable
TARGET = $(BIN_DIR)/fs_aicam

# Source files
# EXCLUDE_DIR = $(SRC_DIR)/Solution/FS_AICAM/core/engine/novatek
SRCS = \
$(SRC_DIR)/solution/main.cpp \
$(SRC_DIR)/solution/FS_AICAM/core/fs_aicam.c \
$(wildcard $(SRC_DIR)/solution/simulator/ui/*.cpp) \
$(wildcard $(SRC_DIR)/solution/FS_AICAM/core/engine/*/*.c) \
$(wildcard $(SRC_DIR)/solution/FS_AICAM/core/engine/*/*/*.c) \
$(wildcard $(SRC_DIR)/solution/FS_AICAM/core/internal/*/*.c) \
$(wildcard $(ONNX_DIR)/src/*/*.cpp) \
$(wildcard $(ONNX_DIR)/src/*.cpp) \

OBJS = $(patsubst %.c, %.o, $(patsubst %.cpp, %.o, $(SRCS)))

# Rules
.PHONY: all clean

all: $(TARGET)

$(BIN_DIR) $(BUILD_DIR):
	mkdir -p $@

$(TARGET): $(OBJS) | $(BIN_DIR)
	$(CC) $(CFLAGS) -o $@ $(OBJS) $(LDFLAGS)

# 개별 소스 파일을 객체 파일로 컴파일
%.o: %.cpp
	$(CC) $(CFLAGS) -c -o $@ $<

%.o: %.cc
	$(CC) $(CFLAGS) -c -o $@ $<

%.o: %.c
	$(CC) $(CFLAGS) -c -o $@ $<

# 의존성 파일 설정
DEPS = $(OBJS:.o=.d)

# 컴파일 시 의존성 파일 생성 (-MMD 옵션 사용)
%.o: %.cpp
	$(CC) $(CFLAGS) -MMD -c -o $@ $<

%.o: %.cc
	$(CC) $(CFLAGS) -MMD -c -o $@ $<

%.o: %.c
	$(CC) $(CFLAGS) -MMD -c -o $@ $<

# 의존성 파일 포함
-include $(DEPS)



clean:
	rm -f $(OBJS)
	rm -f $(BUILD_DIR)/*.o
	rm -f $(BIN_DIR)/*.o
	rm -f $(BUILD_DIR)/*.d
	rm -f $(BIN_DIR)/*.d
	rm -rf $(BUILD_DIR) $(BIN_DIR)