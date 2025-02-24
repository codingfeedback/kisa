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

#include <math.h>
#include <string.h>
#include <assert.h>

#include "fs_postproc_yolov8.h"

void __FsSGSPostprocessYoloV8(float *dest, float *source, int batch_size, int num_classes, int boxes)
{
    /**
     * Emulate SGS postprocessing for YOLOv8
     * - Simply transpose dim 1 and dim 2
     *   -> Convert [B, NC, Boxes] -> [B, Boxes, NC]
     */
    for (int b = 0; b < batch_size; b++)
        for (int i = 0; i < boxes; i++)
            for (int c = 0; c < (num_classes + 4); c++)
                dest[b * boxes * (num_classes + 4) + i * (num_classes + 4) + c] =
                    source[b * (num_classes + 4) * boxes + c * boxes + i];
}

#include <stdio.h>
#ifdef _WIN32
#include <io.h>
#else
#include <unistd.h>
#endif

void __FsPostprocessYoloV8(float *prob, const int input_width, const int input_height, const int batch_size,
                           const int boxes, const int num_classes, const float *conf_thresholds,
                           const float nms_iou_threshold, const int is_nms_agnostic, Box *bboxes, uint32_t *num_bboxes)
{
    YoloDetectionItem dets[MAX_BOX_COUNT] = { {
        .box = {},
        .confs = {},
        .max_conf = 0.0f,
        .max_cls = 0,
    } };
    int nms_picked[MAX_BOX_COUNT] = {1};
    int num_dets = 0;

    // Do not exceed the maximum number of classes 
    assert(num_classes <= POSTPROC_MAX_DETECTION_CLASS_COUNT); // MAX class 200 ea

    // Filter by confidence threshold
    int box_offset = num_classes + 4;
    for (int batch_idx = 0; batch_idx < batch_size; batch_idx++)
    {
        for (int box_idx = 0; box_idx < boxes; box_idx++)
        {

            float *box_ptr = prob + (batch_idx * boxes * box_offset) + box_idx * box_offset;
            float *confs_ptr = box_ptr + 4; // Confidences over N classes

            float max_conf = 0.0;
            int max_cls = 0;

            for (int cls_idx = 0; cls_idx < num_classes; cls_idx++)
            {
                if (confs_ptr[cls_idx] > max_conf)
                {

                    max_conf = confs_ptr[cls_idx];
                    max_cls = cls_idx;
                }
            }



            if (max_conf < conf_thresholds[max_cls])
                continue;


            // Parse box_ptr as YoloBoxProb (cx, cy, w, h order)
            if (num_dets <= MAX_BOX_COUNT)
            {
                // fprintf(stderr, "+ fss: num_dets: %d\n", num_dets);
                
                memcpy(&dets[num_dets].box, box_ptr, sizeof(YoloBoxProb));

                
                memcpy(&dets[num_dets].confs, confs_ptr, sizeof(float) * num_classes);
                dets[num_dets].max_conf = max_conf;
                dets[num_dets].max_cls = max_cls;
            }
            num_dets += 1;
        }
    }

    if (num_dets >= MAX_BOX_COUNT)
    {
        fprintf(stderr, "+ fss: WARNING: Too many detections: %d items - cliping to %d items.\n", num_dets, MAX_BOX_COUNT);
        num_dets = MAX_BOX_COUNT;
    }


    sort_boxes_desc(dets, 0, num_dets - 1);


    nms(dets, num_dets, num_classes, nms_iou_threshold, is_nms_agnostic, nms_picked);


    memset(bboxes, 0, sizeof(Box) * MAX_BOX_COUNT);

    
    *num_bboxes = 0;
    for (int det_idx = 0; det_idx < num_dets; det_idx++)
    {
        if (nms_picked[det_idx] != 1)
            continue;

        if (*num_bboxes <= MAX_BOX_COUNT)
        {
            bboxes[*num_bboxes].cls = dets[det_idx].max_cls;
            bboxes[*num_bboxes].conf = dets[det_idx].max_conf;
            bboxes[*num_bboxes].rx = (dets[det_idx].box.cx - dets[det_idx].box.width / 2) / input_width;
            bboxes[*num_bboxes].ry = (dets[det_idx].box.cy - dets[det_idx].box.height / 2) / input_height;
            bboxes[*num_bboxes].rw = (dets[det_idx].box.width) / input_width;
            bboxes[*num_bboxes].rh = (dets[det_idx].box.height) / input_height;
        }
        else {
            *num_bboxes = MAX_BOX_COUNT;
            break;
        }
        *num_bboxes += 1;
    }
    if (*num_bboxes >= MAX_BOX_COUNT)
    {
        fprintf(stderr, "+ fss: WARNING: Too many detections: %d items - cliping to %d items.\n", num_dets, MAX_BOX_COUNT);
        *num_bboxes = MAX_BOX_COUNT;
    }


}