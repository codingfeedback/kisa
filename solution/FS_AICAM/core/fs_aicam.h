/**************************************************************************
 *
 *       Copyright (c) 2015-2025 by FS Solution Co., Ltd.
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

#ifndef __FS_AICAM_H__
#define __FS_AICAM_H__
#include <stdio.h>
#include <stdint.h>
#include "internal/security/fs_security.h"
#include "internal/common/fs_types.h"

#ifdef _MSC_VER
#if defined(__FS_AICAM_EXPORTS__)
#define __FS_AICAM_API__ __declspec(dllexport)
#else
#define __FS_AICAM_API__ __declspec(dllexport)
#endif
#else
#define __FS_AICAM_API__ __attribute__ ((visibility ("default")))
#endif

/**************************************************************************
 *							User IO Structures
 **************************************************************************/
#define AICAM_INPUT_WIDTH  FS_REOLUTION_QHD_WIDTH
#define AICAM_INPUT_HEIGHT FS_REOLUTION_QHD_HEIGHT

#define MAX_OUT_BBOX_CNT 100

typedef struct FsBBoxStruct {
    float x, y, w, h;
    int cls;
    float conf;
} FsBBox;

typedef struct FsBboxesStruct
{
    FsBBox bbox[MAX_OUT_BBOX_CNT];
    int num_bboxes;
} FsBBoxes;

typedef enum FsAICamClassEnum {
    FS_AICAM_CLASS_PERSON           = 0,
    FS_AICAM_CLASS_FACE             = 1,
    FS_AICAM_CLASS_VEHICLE          = 2,
    FS_AICAM_CLASS_BUS              = 3,
    FS_AICAM_CLASS_TRUK             = 4,
    FS_AICAM_CLASS_MOTORCYCLE       = 5,
    FS_AICAM_CLASS_LICENSE_PLATE    = 6,
} FsAICamClass;

typedef struct FsAICamIOStruct
{
    char certification_string[33];
    char model_string[33];
    char ai_model_dir[256];

    FsBBoxes            /* d_out */  bboxes; // only for debug
} FsAICamIO;

typedef enum FsVideoFormatEnum {
	FS_VIDEO_FORMAT_YONLY		= 0,
	FS_VIDEO_FORMAT_YUV420P 	= 1, // Planar YUV 4:2:0, YYYY UU VV
	FS_VIDEO_FORMAT_YUV422P 	= 2, // Planar YUV 4:2:2, YYYY UUUU VVVV
	FS_VIDEO_FORMAT_RGB24		= 3, // Packed RGB 8:8:8, RGBRGBRGB
} FsVideoFormat;

typedef struct FsVideoFrameStruct {
	int w;
	int h;
	int format;
	unsigned char *data;
} FsVideoFrame;

/**************************************************************************
 *							Define Functions
 **************************************************************************/

 #ifdef __cplusplus
extern "C" {
#endif 

int __FsAICamProcess(FsVideoFrame *p_video_frame, FsAICamIO *aicam_io);
int __FsAICamInit(FsAICamIO *aicam_io);
__FS_AICAM_API__ int aicam_foo(void);


#ifdef __cplusplus
}
#endif 

#endif // __FS_AICAM_H__