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

#include "fs_postproc_base.h"

/**************************************************************************
 *       						Functions
 **************************************************************************/
void swap_dets(YoloDetectionItem *a, YoloDetectionItem *b)
{
    YoloDetectionItem temp = *a;
    *a                     = *b;
    *b                     = temp;
}

int partition_array_desc(YoloDetectionItem *dets, int low, int high)
{
    // Quick sort partition
    float pivot = dets[high].max_conf;
    int   i     = (low - 1);

    for (int j = low; j <= high - 1; j++)
    {
        if (dets[j].max_conf > pivot)
        {
            i++;
            swap_dets(&dets[i], &dets[j]);
        }
    }
    swap_dets(&dets[i + 1], &dets[high]);
    return (i + 1);
}

int partition_array_asc(YoloDetectionItem *dets, int low, int high)
{
    // Quick sort partition
    float pivot = dets[high].max_conf;
    int   i     = (low - 1);

    for (int j = low; j <= high - 1; j++)
    {
        if (dets[j].max_conf < pivot)
        {
            i++;
            swap_dets(&dets[i], &dets[j]);
        }
    }
    swap_dets(&dets[i + 1], &dets[high]);
    return (i + 1);
}

void sort_boxes_desc(YoloDetectionItem *dets, int low, int high)
{
    // Quick sort detections

    if (low < high)
    {
        int pi = partition_array_desc(dets, low, high);

        sort_boxes_desc(dets, low, pi - 1);
        sort_boxes_desc(dets, pi + 1, high);
    }
}

void sort_boxes_asc(YoloDetectionItem *dets, int low, int high)
{
    // Quick sort detections

    if (low < high)
    {
        int pi = partition_array_desc(dets, low, high);

        sort_boxes_asc(dets, low, pi - 1);
        sort_boxes_asc(dets, pi + 1, high);
    }
}

void nms(YoloDetectionItem *dets, int num_dets, int num_classes, const float iou_thresh, int class_agnostic,
         int *nms_picked)
{
    int class_indices[POSTPROC_MAX_DETECTION_CLASS_COUNT] = {0};
    int class_indices_size                                = 0;

    assert(class_agnostic == 0 || class_agnostic == 1);

    // Initialize (all boxes are picked by default)
    for (int idx = 0; idx < num_dets; idx++)
        nms_picked[idx] = 1;

    if (class_agnostic == 0)
    {
        // PRINT_OD("Per-class NMS\n");
        // Do NMS per single class
        for (int class_id = 0; class_id < num_classes; class_id++)
        {
            // PRINT_OD("Running with class ID %d\n", class_id);
            class_indices_size = 0;
            for (int box_idx = 0; box_idx < num_dets; box_idx++)
            {
                if (dets[box_idx].max_cls == class_id)
                    class_indices[class_indices_size++] = box_idx;
            }

            // int nms_current_class_removed = 0;
            // for (int idx = 0; idx < num_dets; idx++)
            //     nms_current_class_removed += (nms_picked[idx] == 0)? -1 : 0;

            agnostic_nms(dets, class_indices, class_indices_size, iou_thresh, nms_picked);

            // for (int idx = 0; idx < num_dets; idx++)
            //     nms_current_class_removed += (nms_picked[idx] == 0)? 1 : 0;
            // PRINT_OD("current class removed boxes: %d\n", nms_current_class_removed);
        }
    }
    else if (class_agnostic == 1)
    {
        // PRINT_OD("Class-agnostic NMS\n");

        // int nms_current_class_removed = 0;
        // for (int idx = 0; idx < num_dets; idx++)
        //     nms_current_class_removed += (nms_picked[idx] == 0)? -1 : 0;

        // Aggregate all class boxes and do Agnostic NMS
        class_indices_size = 0;
        for (int box_idx = 0; box_idx < num_dets; box_idx++)
            class_indices[class_indices_size++] = box_idx;

        agnostic_nms(dets, class_indices, class_indices_size, iou_thresh, nms_picked);

        // for (int idx = 0; idx < num_dets; idx++)
        //     nms_current_class_removed += (nms_picked[idx] == 0)? 1 : 0;
        // PRINT_OD("current class removed boxes: %d\n", nms_current_class_removed);
    }
}

// Class indicies must be sorted by confidence (descending order)!
void agnostic_nms(YoloDetectionItem *dets, int *class_indices, int class_indices_size, const float iou_thresh,
                  int *nms_picked)
{
    // Loop over current class boxes
    for (int ci_index = 0; ci_index < class_indices_size; ci_index++)
    {
        // Box indices are already confidence-sorted
        int box_idx = class_indices[ci_index];

        // Check if current box is removed
        if (nms_picked[box_idx] == 0)
            continue;

        YoloDetectionItem *det = &dets[box_idx];
        for (int others_ci_index = ci_index + 1; others_ci_index < class_indices_size; others_ci_index++)
        {
            int other_box_idx = class_indices[others_ci_index];

            YoloDetectionItem *other_det = &dets[other_box_idx];
            float              iou       = calculate_iou(&det->box, &other_det->box);

            if (iou >= iou_thresh)
            {
                // Remove other box
                nms_picked[other_box_idx] = 0;
            }
        }
    }
}

float calculate_iou(YoloBoxProb *box_a, YoloBoxProb *box_b)
{
    float box_a_x1 = box_a->cx - box_a->width / 2.f;
    float box_a_y1 = box_a->cy - box_a->height / 2.f;
    float box_a_x2 = box_a->cx + box_a->width / 2.f;
    float box_a_y2 = box_a->cy + box_a->height / 2.f;

    float box_b_x1 = box_b->cx - box_b->width / 2.f;
    float box_b_y1 = box_b->cy - box_b->height / 2.f;
    float box_b_x2 = box_b->cx + box_b->width / 2.f;
    float box_b_y2 = box_b->cy + box_b->height / 2.f;

    float x1_max = box_a_x1 > box_b_x1 ? box_a_x1 : box_b_x1;
    float y1_max = box_a_y1 > box_b_y1 ? box_a_y1 : box_b_y1;
    float x2_min = box_a_x2 < box_b_x2 ? box_a_x2 : box_b_x2;
    float y2_min = box_a_y2 < box_b_y2 ? box_a_y2 : box_b_y2;

    float inter_w    = x1_max > x2_min ? 0 : x2_min - x1_max;
    float inter_h    = y1_max > y2_min ? 0 : y2_min - y1_max;
    float inter_area = inter_w * inter_h;
    float box_a_area = (box_a_x2 - box_a_x1) * (box_a_y2 - box_a_y1);
    float box_b_area = (box_b_x2 - box_b_x1) * (box_b_y2 - box_b_y1);

    return inter_area / (box_a_area + box_b_area - inter_area + 1e-9f);
}