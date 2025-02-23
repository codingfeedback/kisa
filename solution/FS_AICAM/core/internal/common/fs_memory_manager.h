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
#if defined(__APPLE__) && defined(__MACH__)
	#include <stdlib.h>
#elif defined(_WIN32) || defined(_WIN64)
	#include <malloc.h>
#endif 
#include <string.h>
#include "../security/fs_security.h"

#if (FS_PROGRAM_ENV == ENV_ADAS_SIMULATOR) || (FS_PROGRAM_ENV == ENV_WINDOWS) || (FS_PROGRAM_ENV == ENV_ARM_UNIX)
#include <memory.h>
#endif // (FS_PROGRAM_ENV == ENV_ADAS_SIMULATOR) || (FS_PROGRAM_ENV == ENV_WINDOWS) || (FS_PROGRAM_ENV == ENV_ARM_UNIX)

#ifndef __FS_MEMORY_MANAGER_H__
#define __FS_MEMORY_MANAGER_H__

#define _fs_memcpy memcpy
#define _fs_memset memset
#define _fs_free free
#define _fs_malloc malloc

#ifdef __cplusplus
extern "C" {
#endif // __cplusplus
	int __fs_fast_memcpy(uint8_t* dst, uint8_t* src, uint32_t size);
	int __fs_fast_memset(void* ptr, int value, uint32_t num);
	int __fs_fast_FF_set(uint8_t* ptr, uint32_t size);
	int __fs_fast_zeroset(uint8_t* ptr, uint32_t size);

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // !__FS_MEMORY_MANAGER_H__
