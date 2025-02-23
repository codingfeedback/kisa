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
#include "fs_memory_manager.h"

/*	This function is huge slower than std::memcpy. Use this only for non-memeset system. */
int __fs_fast_memcpy(uint8_t* dst, uint8_t* src, uint32_t size) {
	uint32_t* _4byte_src = (uint32_t*)src;
	uint32_t* _4byte_dst = (uint32_t*)dst;
	uint32_t loop = size / 4;
	uint32_t lefts = size % 4;
	uint32_t iter = 0;
	for (iter = 0; iter < loop; iter++) 	// 32bit copy
		_4byte_dst[iter] = _4byte_src[iter];

	if (lefts != 0) {
		for (iter = 0; lefts; iter++)		// 8bit copy
			src[loop * 4 + iter] = dst[loop * 4 + iter];
		return loop * 4 + iter;
	}
	else
		return size;
}

int __fs_fast_memset(void* ptr, int value, uint32_t num) {
	uint8_t* pByte = (uint8_t*)ptr;
	uint32_t iter = 0;
	for (iter = 0; iter < num; iter++)
		pByte[iter] = (uint8_t)value;
	return num;
}

int __fs_fast_FF_set(uint8_t* ptr, uint32_t size) {
	uint32_t* _4byte_ptr = (uint32_t*)ptr;
	uint32_t  loop = size / 4;
	uint32_t  lefts = size % 4;
	uint32_t  iter = 0;

	for (iter = 0; iter < loop; iter++) 	// 32bit copy
		_4byte_ptr[iter] = 0xFFFF;
	if (lefts != 0) {
		for (iter = 0; lefts; iter++)		// 8bit copy
			ptr[loop * 4 + iter] = 0xF;
		return loop * 4 + iter;
	}
	else
		return size;
}

int __fs_fast_zeroset(uint8_t* ptr, uint32_t size) {
	uint32_t* _4byte_ptr = (uint32_t*)ptr;
	uint32_t loop = size / 4;
	uint32_t lefts = size % 4;
	uint32_t iter = 0;

	for (iter = 0; iter < loop; iter++) 	// 32bit copy
		_4byte_ptr[iter] = 0x0000;
	if (lefts != 0) {
		for (iter = 0; lefts; iter++)		// 8bit copy
			ptr[loop * 4 + iter] = 0x0;
		return loop * 4 + iter;
	}
	else
		return size;
}
