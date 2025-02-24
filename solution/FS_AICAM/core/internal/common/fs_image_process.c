#include "fs_image_process.h"

#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>


// 큐빅 보간 가중치 계산 함수
float cubic_weight(float x) {
    x = fabs(x);
    if (x <= 1.0f) {
        return (1.5f * x * x * x - 2.5f * x * x + 1.0f);
    }
    else if (x < 2.0f) {
        return (-0.5f * x * x * x + 2.5f * x * x - 4.0f * x + 2.0f);
    }
    else {
        return 0.0f;
    }
}

void fs_cubic_rescale_gray_with_letterbox(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg)
{
    if (!src || !dst || !msg) {
        printf("Invalid input or output buffers.\n");
        return;
    }

    // ROI 설정
    int roi_x = msg->src_x;
    int roi_y = msg->src_y;
    int roi_w = msg->src_w;
    int roi_h = msg->src_h;

    if (roi_x < 0 || roi_y < 0 || roi_w <= 0 || roi_h <= 0 ||
        roi_x + roi_w > src_width || roi_y + roi_h > src_height) {
        printf("Invalid ROI.\n");
        return;
    }

    // Letterbox용 타겟 사이즈
    int target_w = dst_width;
    int target_h = dst_height;

    // 전체 dst를 초기화(배경 검정색)
    memset(dst, 0, target_w * target_h);

    // scale 계산
    float scale_w = (float)target_w / (float)roi_w;
    float scale_h = (float)target_h / (float)roi_h;
    float scale = scale_h < scale_w ? scale_h : scale_w;

    int new_w = (int)(roi_w * scale);
    int new_h = (int)(roi_h * scale);

    // Letterbox 중앙 정렬 오프셋
    int x_offset = (target_w - new_w) / 2;
    int y_offset = (target_h - new_h) / 2;

    // ROI 포인터 설정
    uint8_t* roi_ptr = src + roi_y * src_width + roi_x;

    // 스케일 계산
    float x_scale = (float)roi_w / new_w;

    // 리사이즈 및 Cubic 보간 수행
    for (int dy = 0; dy < new_h; dy++) {
        float sy = dy * ((float)roi_h / new_h); // 입력 이미지의 y 좌표
        int iy = floor(sy);                    // 정수 부분
        float fy = sy - iy;                    // 소수점 부분

        uint8_t* dst_row = dst + ((y_offset + dy) * target_w) + x_offset;

        for (int dx = 0; dx < new_w; dx++) {
            float sx = dx * x_scale;           // 입력 이미지의 x 좌표
            int ix = floor(sx);                // 정수 부분
            float fx = sx - ix;                // 소수점 부분

            // Cubic 보간 수행 (1차원: x 방향만)
            float result = 0.0f;

            for (int n = -1; n <= 2; n++) { // x 방향 (-1 ~ +2)
                int xn = ix + n;
                xn = xn < 0 ? 0 : (xn >= src_width ? src_width - 1 : xn); // 경계 처리

                uint8_t pixel_value = roi_ptr[iy * src_width + xn];
                float weight_x = cubic_weight(fx - n); // x 방향 가중치 계산

                result += pixel_value * weight_x; // 가중치 적용 및 합산
            }

            dst_row[dx] = (uint8_t)(result + 0.5f); // 최종 값 저장(반올림 후 uint8_t로 변환)
        }
    }
}

void fs_bicubic_rescale_gray_with_letterbox(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg)
{
    if (!src || !dst || !msg) {
        printf("Invalid input or output buffers.\n");
        return;
    }

    // ROI 설정
    int roi_x = msg->src_x;
    int roi_y = msg->src_y;
    int roi_w = msg->src_w;
    int roi_h = msg->src_h;

    if (roi_x < 0 || roi_y < 0 || roi_w <= 0 || roi_h <= 0 ||
        roi_x + roi_w > src_width || roi_y + roi_h > src_height) {
        printf("Invalid ROI.\n");
        return;
    }

    // Letterbox용 타겟 사이즈
    int target_w = dst_width;
    int target_h = dst_height;

    // 전체 dst를 초기화(배경 검정색)
    memset(dst, 0, target_w * target_h);

    // scale 계산
    float scale_w = (float)target_w / (float)roi_w;
    float scale_h = (float)target_h / (float)roi_h;
    float scale = scale_h < scale_w ? scale_h : scale_w;

    int new_w = (int)(roi_w * scale);
    int new_h = (int)(roi_h * scale);

    // Letterbox 중앙 정렬 오프셋
    int x_offset = (target_w - new_w) / 2;
    int y_offset = (target_h - new_h) / 2;

    // ROI 포인터 설정
    uint8_t* roi_ptr = src + roi_y * src_width + roi_x;

    // 스케일 계산
    float x_scale = (float)roi_w / new_w;
    float y_scale = (float)roi_h / new_h;

    // 리사이즈 및 큐빅 보간 수행
    for (int dy = 0; dy < new_h; dy++) {
        float sy = dy * y_scale;       // 입력 이미지의 y 좌표
        int iy = floor(sy);            // 정수 부분
        float fy = sy - iy;            // 소수점 부분

        uint8_t* dst_row = dst + ((y_offset + dy) * target_w) + x_offset;

        for (int dx = 0; dx < new_w; dx++) {
            float sx = dx * x_scale;   // 입력 이미지의 x 좌표
            int ix = floor(sx);        // 정수 부분
            float fx = sx - ix;        // 소수점 부분

            // 큐빅 보간 수행 (4x4 픽셀 영역 참조)
            float result = 0.0f;

            for (int m = -1; m <= 2; m++) { // y 방향 (-1 ~ +2)
                int ym = iy + m;
                ym = ym < 0 ? 0 : (ym >= src_height ? src_height - 1 : ym); // 경계 처리

                for (int n = -1; n <= 2; n++) { // x 방향 (-1 ~ +2)
                    int xn = ix + n;
                    xn = xn < 0 ? 0 : (xn >= src_width ? src_width - 1 : xn); // 경계 처리

                    uint8_t pixel_value = roi_ptr[ym * src_width + xn];
                    float weight_x = cubic_weight(fx - n); // x 방향 가중치 계산
                    float weight_y = cubic_weight(fy - m); // y 방향 가중치 계산

                    result += pixel_value * weight_x * weight_y; // 가중치 적용 및 합산
                }
            }

            dst_row[dx] = (uint8_t)(result + 0.5f); // 최종 값 저장(반올림 후 uint8_t로 변환)
        }
    }
}

void fs_bilinear_rescale_gray_with_letterbox(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg)
{
    if (!src || !dst || !msg) {
        printf("Invalid input or output buffers.\n");
        return;
    }

    // ROI 설정
    int roi_x = msg->src_x;
    int roi_y = msg->src_y;
    int roi_w = msg->src_w;
    int roi_h = msg->src_h;

    if (roi_x < 0 || roi_y < 0 || roi_w <= 0 || roi_h <= 0 ||
        roi_x + roi_w > src_width || roi_y + roi_h > src_height) {
        printf("Invalid ROI.\n");
        return;
    }

    // Letterbox용 타겟 사이즈
    int target_w = dst_width;
    int target_h = dst_height;

    // 전체 dst를 0으로 초기화(배경을 검정으로)
    memset(dst, 0, target_w * target_h * sizeof(uint8_t));

    // scale 계산 (원본 비율 유지)
    float scale = (float)target_w / (float)roi_w;
    float scale_h = (float)target_h / (float)roi_h;
    if (scale_h < scale) {
        scale = scale_h;
    }

    int new_w = (int)(roi_w * scale);
    int new_h = (int)(roi_h * scale);

    // Letterbox 중앙 정렬 오프셋
    int x_offset = (target_w - new_w) / 2;
    int y_offset = (target_h - new_h) / 2;

    // Bilinear interpolation 준비
    // src에서 ROI 부분만 읽을 것이므로 포인터 계산
    uint8_t* roi_ptr = src + roi_y * src_width + roi_x;

    // scale factor (float)
    float x_scale = (float)roi_w / (float)new_w;
    float y_scale = (float)roi_h / (float)new_h;

    // precompute x,y mapping & fractional
    int* x_map = (int*)malloc(new_w * sizeof(int));
    float* x_f = (float*)malloc(new_w * sizeof(float));
    int* y_map = (int*)malloc(new_h * sizeof(int));
    float* y_f = (float*)malloc(new_h * sizeof(float));

    for (int dx = 0; dx < new_w; dx++) {
        float sx = dx * x_scale;
        int ix = (int)floor(sx);
        float fx = sx - ix;
        if (ix < 0) ix = 0;
        if (ix >= roi_w - 1) {
            ix = roi_w - 2; // 경계 처리
            fx = 1.0f;
        }
        x_map[dx] = ix;
        x_f[dx] = fx;
    }

    for (int dy = 0; dy < new_h; dy++) {
        float sy = dy * y_scale;
        int iy = (int)floor(sy);
        float fy = sy - iy;
        if (iy < 0) iy = 0;
        if (iy >= roi_h - 1) {
            iy = roi_h - 2;
            fy = 1.0f;
        }
        y_map[dy] = iy;
        y_f[dy] = fy;
    }

    // Bilinear Resample
    for (int dy = 0; dy < new_h; dy++) {
        int iy = y_map[dy];
        float fy = y_f[dy];
        uint8_t* row1 = roi_ptr + iy * src_width;
        uint8_t* row2 = roi_ptr + (iy + 1) * src_width;

        // dst 행 포인터
        uint8_t* dst_row = dst + (y_offset + dy) * target_w + x_offset;

        for (int dx = 0; dx < new_w; dx++) {
            int ix = x_map[dx];
            float fx = x_f[dx];

            // 픽셀 4개
            uint8_t p1 = row1[ix];       // (ix, iy)
            uint8_t p2 = row1[ix + 1];   // (ix+1, iy)
            uint8_t p3 = row2[ix];       // (ix, iy+1)
            uint8_t p4 = row2[ix + 1];   // (ix+1, iy+1)

            float w1 = (1.0f - fx) * (1.0f - fy);
            float w2 = fx * (1.0f - fy);
            float w3 = (1.0f - fx) * fy;
            float w4 = fx * fy;

            float val = p1 * w1 + p2 * w2 + p3 * w3 + p4 * w4;
            dst_row[dx] = (uint8_t)(val + 0.5f);
        }
    }

    // 메모리 해제
    free(x_map);
    free(x_f);
    free(y_map);
    free(y_f);

    // 이 시점에서 dst에는 Letterbox된 이미지가 들어있음
    // 성능 추가 최적화:
    // - float 대신 fixed-point
    // - OpenMP 병렬처리
    // - SSE/NEON 활용 등을 고려 가능
}


// Bilinear Interpolation
void fs_bilinear_rescale_gray(    
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg)
{
    if (!src)printf("src null \n");
    if (!dst)printf("dst null \n");
    if (!msg)printf("msg null \n");
    if (!src || !dst || !msg) {
        printf("Invalid input or output buffers.\n");
        return;
    }

    int src_x = msg->src_x;
    int src_y = msg->src_y;
    int src_w = msg->src_w;
    int src_h = msg->src_h;
    int dst_w = msg->dst_w;
    int dst_h = msg->dst_h;

    // Scale factors
    float x_scale = (float)src_w / dst_w;
    float y_scale = (float)src_h / dst_h;

    for (int dy = 0; dy < dst_h; dy++) {
        for (int dx = 0; dx < dst_w; dx++) {
            // Source coordinates in floating point
            float src_fx = src_x + dx * x_scale;
            float src_fy = src_y + dy * y_scale;

            // Top-left corner
            int x0 = (int)src_fx;
            int y0 = (int)src_fy;

            // Ensure within bounds
            int x1 = (x0 + 1 < src_width) ? x0 + 1 : x0;
            int y1 = (y0 + 1 < src_height) ? y0 + 1 : y0;

            // Interpolation weights
            float wx = src_fx - x0;
            float wy = src_fy - y0;

            // Bilinear interpolation
            uint8_t top_left = src[y0 * src_width + x0];
            uint8_t top_right = src[y0 * src_width + x1];
            uint8_t bottom_left = src[y1 * src_width + x0];
            uint8_t bottom_right = src[y1 * src_width + x1];

            float top = top_left + wx * (top_right - top_left);
            float bottom = bottom_left + wx * (bottom_right - bottom_left);
            float value = top + wy * (bottom - top);

            // Write to destination
            dst[dy * dst_width + dx] = (uint8_t)value;
        }
    }
}

// Grayscale Subsampling
void fs_subsample_rescale_gray(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg)
{
    if (!src || !dst || !msg) {
        printf("Invalid input or output buffers.\n");
        return;
    }

    int src_x = msg->src_x;
    int src_y = msg->src_y;
    int src_w = msg->src_w;
    int src_h = msg->src_h;
    int dst_w = msg->dst_w;
    int dst_h = msg->dst_h;

    // Scale factors
    float x_scale = (float)src_w / dst_w;
    float y_scale = (float)src_h / dst_h;

    for (int dy = 0; dy < dst_h; dy++) {
        for (int dx = 0; dx < dst_w; dx++) {
            // Source coordinates in floating point
            float src_fx = src_x + dx * x_scale;
            float src_fy = src_y + dy * y_scale;

            // Top-left corner
            int x0 = (int)src_fx;
            int y0 = (int)src_fy;

            // Write to destination
            dst[dy * dst_width + dx] = src[y0 * src_width + x0];
        }
    }
}


void fs_bilinear_rescale_rgb(
    uint8_t* src, int src_width, int src_height,
    uint8_t* dst, int dst_width, int dst_height,
    FsRescaleMsg* msg)
{
    int dx, dy, c;
    int x0, y0, x1, y1;
    float src_fx, src_fy;
    float wx, wy;
    float top, bottom, value;
    int src_x, src_y, region_src_w, region_src_h;
    int region_dst_w, region_dst_h;
    float x_scale, y_scale;

    if (!src)
        printf("src null \n");
    if (!dst)
        printf("dst null \n");
    if (!msg)
        printf("msg null \n");
    if (!src || !dst || !msg) {
        printf("Invalid input or output buffers.\n");
        return;
    }

    /* msg로부터 소스 및 목적 영역 정보를 가져옴 */
    src_x = msg->src_x;
    src_y = msg->src_y;
    region_src_w = msg->src_w;
    region_src_h = msg->src_h;
    region_dst_w = msg->dst_w;
    region_dst_h = msg->dst_h;

    /* 스케일 팩터 계산 (소스 영역의 크기를 목적 영역의 크기로 나눔) */
    x_scale = (float)region_src_w / (float)region_dst_w;
    y_scale = (float)region_src_h / (float)region_dst_h;

    for (dy = 0; dy < region_dst_h; dy++) {
        for (dx = 0; dx < region_dst_w; dx++) {
            /* 목적 이미지의 좌표에 해당하는 소스 좌표 */
            src_fx = src_x + dx * x_scale;
            src_fy = src_y + dy * y_scale;

            /* 소스 좌표의 정수 부분(좌상단) */
            x0 = (int)src_fx;
            y0 = (int)src_fy;

            /* 경계 체크 후 우측, 하단 좌표 */
            x1 = (x0 + 1 < src_width) ? x0 + 1 : x0;
            y1 = (y0 + 1 < src_height) ? y0 + 1 : y0;

            /* 보간을 위한 가중치 */
            wx = src_fx - x0;
            wy = src_fy - y0;

            for (c = 0; c < 3; c++) {
                uint8_t tl, tr, bl, br;
                tl = src[(y0 * src_width + x0) * 3 + c];
                tr = src[(y0 * src_width + x1) * 3 + c];
                bl = src[(y1 * src_width + x0) * 3 + c];
                br = src[(y1 * src_width + x1) * 3 + c];

                /* 수평 보간 */
                top = tl + wx * (tr - tl);
                bottom = bl + wx * (br - bl);

                /* 수직 보간 */
                value = top + wy * (bottom - top);

                /* dst는 전체 행의 폭(dst_width)을 사용하여 채움 */
                dst[(dy * dst_width + dx) * 3 + c] = (uint8_t)value;
            }
        }
    }
}