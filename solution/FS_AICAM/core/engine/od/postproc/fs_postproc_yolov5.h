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

#ifndef _FS_POSTPROC_YOLOV5_H_
#define _FS_POSTPROC_YOLOV5_H_

#ifdef __cplusplus
extern "C" 
{
#endif // __cplusplus

    void __FsSGSPostprocessYoloV5(float *pfBBox, float *pfClass, float *pfScore, float *pfDetect, float *model_output,
                                  float nms_iou_thresh, float nms_conf_thresh_single, int batch_size, int boxes,
                                  int num_classes);
    void __FsPostprocessYoloV5(float *prob_box, float *prob_class, float *prob_score, float *prob_detect,
                               float *per_class_conf_threshold, Box *bboxes, uint32_t *num_bboxes);

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // _FS_POSTPROC_YOLOV5_H_