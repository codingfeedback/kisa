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

#ifndef _FS_POSTPROC_BASE_H_
#define _FS_POSTPROC_BASE_H_

// YOLOv5/v8 default values
// #define POSTPROC_NMS_CONF_THRESH 0.25f
// #define POSTPROC_NMS_IOU_THRESH 0.45f

// Will limit detection output parsing and NMS
#define MAX_BOX_COUNT 200

// Has noting to do with real class counts
// #define POSTPROC_MAX_DETECTION_CLASS_COUNT 80
#define POSTPROC_MAX_DETECTION_CLASS_COUNT 200

typedef struct
{
    int   cls;
    float conf; /* 0.0 ~ 1.0 */
    float rx;   /* 0.0 ~ 1.0 */
    float ry;   /* 0.0 ~ 1.0 */
    float rw;   /* 0.0 ~ 1.0 */
    float rh;   /* 0.0 ~ 1.0 */
} Box;

typedef struct
{
    float cx;
    float cy;
    float width;
    float height;
} YoloBoxProb;

typedef struct
{
    YoloBoxProb box;
    float       confs[POSTPROC_MAX_DETECTION_CLASS_COUNT];
    float       max_conf;
    int         max_cls;
} YoloDetectionItem;

#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

void  sort_boxes_desc(YoloDetectionItem *dets, int low, int high);
void  sort_boxes_asc(YoloDetectionItem *dets, int low, int high);
void  nms(YoloDetectionItem *dets, int num_dets, int classes, const float iou_thresh, int class_agnostic,
          int *nms_picked);
void  agnostic_nms(YoloDetectionItem *dets, int *class_indices, int class_indices_size, float iou_thresh,
                   int *nms_picked);
float calculate_iou(YoloBoxProb *box_a, YoloBoxProb *box_b);

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // _FS_POSTPROC_BASE_H_