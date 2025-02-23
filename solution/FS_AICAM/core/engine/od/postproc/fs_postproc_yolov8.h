/**************************************************************************
 *
 *       Copyright (c) 2015-2024 by FS Solution Co., Ltd.
 *
 *  This software is copyrighted by and is the property of FS Solution
 *  Co., Ltd.. All rights are reserved by FS Solution Co., Ltd..
 *  This software may only be used in accordance with the corresponding
 *  license agreement. Any unauthorized use, duplication, distribution,
 *  or disclosure of this software is expressly forbidden.
 *
 *  This Copyright notice MUST not be removed or modified without prior
 *  written consent of FS Solution Co., Ltd..
 *
 *
 *  FS Solution Co., Ltd.
 *  Pangyo Innovation Lab Room 1409-1411, 11, Geumto-ro 80 beon-gil,
 *  Sujeong-gu, Seongnam-si, Gyeonggi-do, Republic of Korea
 *
 **************************************************************************/

#include <stdint.h>

#include "fs_postproc_base.h"

#ifndef _FS_POSTPROC_YOLOV8_H_
#define _FS_POSTPROC_YOLOV8_H_

/**************************************************************************
 *       						Defines
 **************************************************************************/
#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

void __FsSGSPostprocessYoloV8(float *data_ptr, float *model_output, int batch_size, int num_classes, int boxes);
void __FsPostprocessYoloV8(float *prob, const int input_width, const int input_height, const int batch_size,
                           const int boxes, const int num_classes, const float *conf_thresholds,
                           const float nms_iou_threshold, const int is_nms_agnostic, Box *bboxes, uint32_t *num_bboxes);

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // _FS_POSTPROC_YOLOV8_H_