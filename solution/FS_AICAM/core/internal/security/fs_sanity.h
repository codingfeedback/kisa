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

#include "stdint.h" // uint32_t

#ifndef __FS_SANITY_H__
#define __FS_SANITY_H__

/**************************************************************************
 *						Sanity Check Defines
 **************************************************************************/
//* Change folder for device specifically!!!
#define VENDOR_FIRMWARE_VERIFY_PATH "/opt/app/default_config/IX3000"

// IX3000_1.0.0.RC5.FSS1
// #define VENDOR_FIRMWARE_HASH "de6d62dca000890f7f0c7246e4b579a1"

// IX3000_1.0.0.RC6.FSS1
// #define VENDOR_FIRMWARE_HASH "082e62dc3a7e57a17cfbc9614c2dbb03"

/**************************************************************************
 *						Sanity Check Functions
 **************************************************************************/
#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

// #if FS_PROGRAM_ENV == ENV_SIGMASTER
#if FS_PROGRAM_ENV == ENV_WINDOWS || FS_PROGRAM_ENV == ENV_MACOS
int __FsSanityCheckVendorFw(void);

#endif // FS_PROGRAM_ENV == ENV_SIGMASTER

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // !__FS_SANITY_H__
