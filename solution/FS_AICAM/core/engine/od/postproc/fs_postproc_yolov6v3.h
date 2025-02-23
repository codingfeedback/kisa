#ifndef __FS_POSTPROC_YOLOV6V3_H__
#define __FS_POSTPROC_YOLOV6V3_H__
#include "internal/common/fs_types.h"
#include "fs_aicam.h"


// 고정된 Feature Shape과 FPN Strides
#define NMS_YOLOV6V3_THRES    0.5
#define NUM_YOLOV6V3_FEATURES 3
#define MAX_YOLOV6V3_ANCHORS 8400 // 최대 앵커 개수 (80x80 + 40x40 + 20x20)


typedef struct {
    FsPointF anchor_points[MAX_YOLOV6V3_ANCHORS];
    float stride_tensor[MAX_YOLOV6V3_ANCHORS];
    int total_anchors; // 전체 앵커 개수
} AnchorData;

#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

    void generate_anchors_minimal(AnchorData* anchor_data, float grid_cell_offset);
    void print_anchors(const AnchorData* anchor_data);
    void decode_yolov6_exported(
        float* preds,    // 84 x 8400 = 705600 float
        float* conf_thresh,
        AnchorData* anchor_data,
        FsBBoxes* result,
        int num_classes
    );

#ifdef __cplusplus
}
#endif // __cplusplus


#endif // !__FS_POSTPROC_YOLOV6V3_H__