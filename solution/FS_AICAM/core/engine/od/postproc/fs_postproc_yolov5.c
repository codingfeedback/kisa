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

#include "fs_postproc_yolov5.h"

void __FsSGSPostprocessYoloV5(float *pfBBox, float *pfClass, float *pfScore, float *pfDetect, float *model_output,
                              float nms_iou_thresh, float nms_conf_thresh_single, int batch_size, int boxes,
                              int num_classes)
{
    /**
     * Emulate SGS postprocessing for YOLOv5
     * - Model output: [B, Boxes, NC+5]
     *   -> pfBBox:  [B, 4] [ymin, xmin, ymax, xmax], range: 0.0~1.0
     *   -> pfClass: [B, 1] [idx]
     *   -> pfScore: [B, 1] [score]
     *   -> pfDetect:[B, 1] [detected boxes]
     */
    int total_boxes = 0;
    for (int b = 0; b < batch_size; b++)
    {
        YoloDetectionItem dets[MAX_BOX_COUNT]       = {0};
        int               nms_picked[MAX_BOX_COUNT] = {1};
        int               num_dets                       = 0;

        for (int i = 0; i < boxes; i++)
        {
            // Cx, Cy, W, H, prob, cls1, cls2, ...
            float *box_prob = &model_output[b * boxes * (num_classes * 5) + i * (num_classes * 5)];

            float max_conf = .0f;
            int   max_cls  = -1;

            float  conf = box_prob[4];
            float *cls  = &box_prob[5];
            for (int c = 0; c < num_classes; c++)
            {
                float box_conf = cls[c] * conf;
                if (box_conf > max_conf)
                {
                    max_conf = box_conf;
                    max_cls  = c;
                }
            }

            if (max_conf < nms_conf_thresh_single)
                continue;

            dets[num_dets++].box.cx     = box_prob[0];
            dets[num_dets++].box.cy     = box_prob[1];
            dets[num_dets++].box.width  = box_prob[2];
            dets[num_dets++].box.height = box_prob[3];
            dets[num_dets++].max_conf   = max_conf;
            dets[num_dets++].max_cls    = max_cls;
        }

        // Sort boxes by the confidence threshold
        sort_boxes_desc(dets, 0, num_dets - 1);

        // Do NMS over detections
        int is_class_agnostic = 1;
        nms(dets, num_dets, num_classes, nms_iou_thresh, is_class_agnostic, nms_picked);

        // Write boxes (only which survives NMS)
        for (int det_idx = 0; det_idx < num_dets; det_idx++)
        {
            if (nms_picked[det_idx] != 1)
                continue;

            float *c_pfBBox  = &pfBBox[b * batch_size * 4 + total_boxes * 4];
            float *c_pfClass = &pfClass[b * batch_size * 1 + total_boxes * 1];
            float *c_pfScore = &pfScore[b * batch_size * 1 + total_boxes * 1];

            c_pfBBox[0] = dets[det_idx].box.cy - dets[det_idx].box.height / 2; // ymin
            c_pfBBox[1] = dets[det_idx].box.cx - dets[det_idx].box.width / 2;  // xmin
            c_pfBBox[2] = dets[det_idx].box.cy + dets[det_idx].box.height / 2; // ymax
            c_pfBBox[3] = dets[det_idx].box.cx + dets[det_idx].box.width / 2;  // xmax

            *c_pfClass = (float)dets[det_idx].max_cls;
            *c_pfScore = dets[det_idx].max_conf;

            total_boxes += 1;
        }
    }

    *pfDetect = (float)total_boxes;
}

void __FsPostprocessYoloV5(float *prob_box, float *prob_class, float *prob_score, float *prob_detect,
                           float *per_class_conf_threshold, Box *bboxes, uint32_t *num_bboxes)
{
    int od_out_all_box_count = (int)round(*prob_detect);
    if (od_out_all_box_count > MAX_BOX_COUNT)
        od_out_all_box_count = MAX_BOX_COUNT;

    // Initialize box list every frame
    memset(bboxes, 0, sizeof(Box) * MAX_BOX_COUNT);

    *num_bboxes   = 0;
    int   box_idx = 0;
    float xmin, xmax, ymin, ymax;
    for (int i = 0; i < od_out_all_box_count; i++)
    {
        int class_id = (int)(prob_class[i]);

        // Skip below specific OD threshold
        if (prob_score[i] < per_class_conf_threshold[class_id])
            continue;

        bboxes[box_idx].cls  = class_id;
        bboxes[box_idx].conf = prob_score[i];

        // Relative (0~1)
        ymin = prob_box[i * 4 + 0];
        xmin = prob_box[i * 4 + 1];
        ymax = prob_box[i * 4 + 2];
        xmax = prob_box[i * 4 + 3];

        bboxes[box_idx].rx = xmin;
        bboxes[box_idx].ry = ymin;
        bboxes[box_idx].rw = xmax - xmin;
        bboxes[box_idx].rh = ymax - ymin;

        box_idx++;
    }

    *num_bboxes = box_idx;
}