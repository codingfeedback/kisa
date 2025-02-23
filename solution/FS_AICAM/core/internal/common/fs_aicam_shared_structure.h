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
#include "internal/security/fs_security.h"
#include "engine/od/fs_od_type.h"

#ifndef __FS_AICAM_SHARED_STRUCTURE_H__
#define __FS_AICAM_SHARED_STRUCTURE_H__
/**************************************************************************
				Common Defines for All DLPR Solutions
**************************************************************************/

/**************************************************************************
				Shared Parameters for All DLPR Solutions
**************************************************************************/
typedef struct AICamSharedParamsStruct {
	int initialized;
	int security_check;
	int gps_initialized;

	int front_frame_count;
	int front_init_speed;
	
	uint8_t date_limit_set;
	uint8_t time_lock_set;
	
	FsOdParams od_params;
	// FsLprParams lpr_params;

} AICamSharedParams;

#endif // !__FS_AICAM_SHARED_STRUCTURE_H__
