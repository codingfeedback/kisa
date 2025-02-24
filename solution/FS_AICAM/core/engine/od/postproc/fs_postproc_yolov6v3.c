#include "fs_postproc_yolov6v3.h"

// #include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>


/**************************************************************************
 *							     Make Anchors (for AF)
 **************************************************************************/
// 고정된 Feature Shape과 FPN Strides
const int feature_shapes[NUM_YOLOV6V3_FEATURES][2] = {
    {80, 80}, // 64 채널
    {40, 40}, // 128 채널
    {20, 20}  // 256 채널
};
const int fpn_strides[NUM_YOLOV6V3_FEATURES] = {8, 16, 32}; // Stride

// Anchor Points 및 Stride Tensor 생성 함수
void generate_anchors_minimal(AnchorData* anchor_data, float grid_cell_offset) {
    int total_anchors = 0;

    for (int i = 0; i < NUM_YOLOV6V3_FEATURES; i++) {
        int height = feature_shapes[i][0];
        int width = feature_shapes[i][1];
        float stride = (float)fpn_strides[i];

        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {
                // Anchor Point 계산
                float anchor_x = (float)(x + grid_cell_offset) ;
                float anchor_y = (float)(y + grid_cell_offset) ;

                // Anchor Point 저장
                anchor_data->anchor_points[total_anchors].x = anchor_x;
                anchor_data->anchor_points[total_anchors].y = anchor_y;

                // Stride 저장
                anchor_data->stride_tensor[total_anchors] = stride;

                total_anchors++;
            }
        }
    }

    anchor_data->total_anchors = total_anchors;
}

// Anchor Points 및 Stride Tensor 출력 함수 (디버깅용)
void print_anchors(const AnchorData* anchor_data) {
    // for (int i = 0; i < anchor_data->total_anchors; i++) {
    for (int i = 0; i < 10; i++) {
        printf("Anchor Point: (%.2f, %.2f), Stride: %.2f\n",
               anchor_data->anchor_points[i].x,
               anchor_data->anchor_points[i].y,
               anchor_data->stride_tensor[i]);
    }
}

/**************************************************************************
 *							     NMS
 **************************************************************************/

// 두 박스 간 IoU 계산 함수
static float iou_yolov6(FsBBox a, FsBBox b) {
    float x1 = fmaxf(a.x, b.x);
    float y1 = fmaxf(a.y, b.y);
    float x2 = fminf(a.x + a.w, b.x + b.w);
    float y2 = fminf(a.y + a.h, b.y + b.h);

    float inter_w = x2 - x1;
    float inter_h = y2 - y1;

    float inter_area = 0.0f;
    if (inter_w > 0 && inter_h > 0) {
        inter_area = inter_w * inter_h;
    }

    float a_area = a.w * a.h;
    float b_area = b.w * b.h;
    float union_area = a_area + b_area - inter_area;

    if (union_area <= 0.0f) return 0.0f;

    return inter_area / union_area;
}

// confidence 기준 내림차순 정렬을 위한 비교 함수
static int compare_conf(const void* a, const void* b) {
    FsBBox* boxA = (FsBBox*)a;
    FsBBox* boxB = (FsBBox*)b;
    if (boxA->conf > boxB->conf) return -1;
    else if (boxA->conf < boxB->conf) return 1;
    return 0;
}

// nms_thresh: IoU threshold
void nms_yolov6(FsBBoxes* dets, float nms_thresh) {

    if (dets->num_bboxes <= 1) return;


    qsort(dets->bbox, dets->num_bboxes, sizeof(FsBBox), compare_conf);

    int keep[MAX_OUT_BBOX_CNT];
    memset(keep, 1, sizeof(keep)); 

    for (int i = 0; i < dets->num_bboxes; i++) {
        if (!keep[i]) continue; 
        for (int j = i + 1; j < dets->num_bboxes; j++) {
            if (!keep[j]) continue;

            float overlap = iou_yolov6(dets->bbox[i], dets->bbox[j]);
            if (overlap > nms_thresh) {
                keep[j] = 0; 
            }
        }
    }

    // only remain keep == 1
    int count = 0;
    for (int i = 0; i < dets->num_bboxes; i++) {
        if (keep[i]) {
            if (count < i) {
                dets->bbox[count] = dets->bbox[i];
            }
            count++;
        }
    }
    dets->num_bboxes = count;
}


#define INFINITY 1e8
void decode_yolov6_exported(
    float* preds,    // 84 x 8400 = 705600 float
    float* conf_thresh,
    AnchorData* anchor_data,
    FsBBoxes* result,
    int num_classes
) {
    
    printf("##pred_idx %d, score %.2f \n", 53632, preds[53632]);
    // 1. 먼저 threshold를 넘어서는 detection의 개수 계산
    int count = 0;
    // W: class + box, H : anchor
    for (int anchor_idx = 0; anchor_idx < MAX_YOLOV6V3_ANCHORS; anchor_idx++) {
        
        float max_conf = -INFINITY;
        int max_class_id = -1;
        int pred_width = MAX_YOLOV6V3_ANCHORS;
        //int pred_idx = anchor_idx * pred_width;
        
        int pred_idx = 0;
        for (int c = 0; c < num_classes; c++) {
            //printf("c : %d pred_idx %d \n", c, pred_idx);
            pred_idx = pred_width * (4 + c) + anchor_idx;
            float score = preds[pred_idx];
            if (score > max_conf) {
                
                max_conf = score;
                max_class_id = c;
            }
        }

        if (max_conf < conf_thresh[max_class_id])
            continue;
        //printf("max conf : %.2f \n ", max_conf);
        if (count > MAX_OUT_BBOX_CNT-2) {
            break;
        }
        //pred_idx = pred_width * (4 + max_class_id) + anchor_idx;
        //printf("pred_idx %d, score %.2f \n", pred_idx, preds[pred_idx]);
        float x_center = preds[anchor_idx];
        float y_center = preds[MAX_YOLOV6V3_ANCHORS * 1 + anchor_idx];
        float w = preds[MAX_YOLOV6V3_ANCHORS * 2 + anchor_idx];
        float h = preds[MAX_YOLOV6V3_ANCHORS * 3 + anchor_idx];
        float x0 = x_center - w * 0.5f;
        float y0 = y_center - h * 0.5f;
        float box_objectness = preds[MAX_YOLOV6V3_ANCHORS * 4 + anchor_idx];


        result->bbox[count].x = x0;
        result->bbox[count].y = y0;
        result->bbox[count].w = w;
        result->bbox[count].h = h;
        result->bbox[count].conf = max_conf;
        result->bbox[count].cls = max_class_id;

        count++;
    }
    
    
    result->num_bboxes = count;

    if (count == 0) {
        // 검출이 없으므로 바로 반환
        return;
    }
    
    
    int idx = 0;
    // W: class + box, H : anchor
    for (int anchor_idx = 0; anchor_idx < MAX_YOLOV6V3_ANCHORS; anchor_idx++) {
        
        float max_conf = -INFINITY;
        int max_class_id = -1;
        int pred_width = num_classes + 4;
        for (int c = 0; c < num_classes; c++) {
            float score = preds[anchor_idx * pred_width + c];
            if (score > max_conf) {
                max_conf = score;
                max_class_id = c;
            }
        }

        if (max_conf <= conf_thresh[max_class_id]) {
            continue;
        }

        // float nms_thresh = 0.5f; 
        nms_yolov6(result, NMS_YOLOV6V3_THRES);
        
    }
}



