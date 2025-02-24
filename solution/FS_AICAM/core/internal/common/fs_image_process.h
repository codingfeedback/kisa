#ifndef __FS_IMAGE_PROCESS_H__
#define __FS_IMAGE_PROCESS_H__

#include "internal/common/fs_types.h"
void fs_cubic_rescale_gray_with_letterbox(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg);
void fs_bicubic_rescale_gray_with_letterbox(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg);
void fs_bilinear_rescale_gray_with_letterbox(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg);
void fs_bilinear_rescale_gray(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg);
void fs_subsample_rescale_gray(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg);
void fs_bilinear_rescale_rgb(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg);
#endif // !__FS_IMAGE_PROCESS_H__