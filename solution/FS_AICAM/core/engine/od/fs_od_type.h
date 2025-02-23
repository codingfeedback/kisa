#ifndef __FS_OD_TYPE_H__
#define __FS_OD_TYPE_H__

#include <stdio.h>
#include <stdint.h>
#include "internal/common/fs_types.h"

#include "engine/od/postproc/fs_postproc_yolov6v3.h"

#define MAX_BOX_COUNT 200

typedef struct FsOdParamsStruct
{
	uint8_t initialized;
	char ai_model_dir[FILENAME_MAX]; // 1024

	int od_model_mode;

	FsNetBox bboxs[MAX_BOX_COUNT];
	int num_of_bboxs;

	AnchorData anchor_data; // for yolov6v3

} FsOdParams;
#endif // ! __FS_OD_TYPE_H__