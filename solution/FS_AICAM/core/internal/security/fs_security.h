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

#ifndef __FS_SECURITY_H__
#define __FS_SECURITY_H__
// #include "internal/common/fs_gfx_api.h"

/**************************************************************************
 *							Main Setting
 *Set 'FS_PROGRAM_ENV' to 'ENV_UNIX' for faster codes or time check functions
 **************************************************************************/

#define ENV_WINDOWS     0
#define ENV_ARM_UNIX    1
#define ENV_SIGMASTER   2
#define ENV_AMBA        3
#define ENV_NOVATEK     4
#define ENV_MACOS       5

// Automatically choose by compiler type (MSVC or GCC)
#ifdef _MSC_VER
#define FS_PROGRAM_ENV ENV_WINDOWS
#elif defined(__APPLE__) && defined(__MACH__)
    #define FS_PROGRAM_ENV ENV_MACOS
    // #define FS_PROGRAM_ENV ENV_WINDOWS
#elif defined(__GNUC__) || defined(__GNUG__)
#define FS_PROGRAM_ENV ENV_NOVATEK
#endif


/**************************************************************************
 *						Callback FPS of AICAM Functions
 **************************************************************************/

#define AICAM_FPS 15 // TBD

/**************************************************************************
 *							Time Lock Setting
 **************************************************************************/

#define DATE_LIMIT_STATE FS_DISABLE
#define DATE_LIMIT_YEAR 2024
#define DATE_LIMIT_MONTH 12
#define DATE_LIMIT_DAY 31

#define TIME_LOCK_STATE FS_DISABLE
#define HOW_MANY_HOURS_SET 2
#define TIME_LOCK_COUNT (HOW_MANY_HOURS_SET * 60 * 60) * AICAM_FPS // ( hours * minute * second ) * Solution_FPS

/**************************************************************************
 *     						Debug Functions
 **************************************************************************/
#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <time.h>

#if FS_PROGRAM_ENV == ENV_NOVATEK
#include <sys/time.h>
#endif
static inline void fs_printf(const char *format, ...)
{
    va_list args;
    va_start(args, format);
    fprintf(stderr, "\033[1;33m");
    vfprintf(stderr, format, args);
    fprintf(stderr, "\033[0m");
    va_end(args);
}



#define FS_LOG_PATH    "/mnt/custom/app/Fss/log/fs_log.txt"

static inline void fs_log_printf(const char *category, const char *format, va_list args)
{
    FILE *fp;    

    fp = fopen(FS_LOG_PATH, "a");
    if(fp == NULL) {
        perror("Error open log file\n");
        return;
    }
#if 0 
    {
        struct timeval tv;
        time_t rawtime;
        struct tm *timeinfo;
        char time_buf[100];
        gettimeofday(&tv, NULL);
        rawtime = tv.tv_sec;
        timeinfo = localtime(&rawtime);

        strftime(time_buf, sizeof(time_buf), "%Y-%m-%d %H:%M:%S", timeinfo);
        fprintf(fp, "[%s.%03ld] ", time_buf, tv.tv_usec / 1000);
    }    
#endif    
    //va_start(args, format);
    fprintf(fp, "%-6s | %-5s | ", "fss", category);
    fprintf(fp, format, args);
    //va_end(args);
    fclose(fp);
}

static inline void fs_cat_printf(const char *category, const char *format, ...)
{
    va_list args;
    va_start(args, format);
   
    //fs_log_printf(category, format, args);

    fprintf(stderr, "\033[1;33m%-6s | %-5s | ", "fss", category);
    vfprintf(stderr, format, args);
    fprintf(stderr, "\033[0m");
    va_end(args);
}

static inline void fs_red_printf(const char *category, const char *format, ...)
{
    va_list args;
    va_start(args, format);
   
    //fs_log_printf(category, format, args);

    fprintf(stderr, "\033[1;31m%-6s | %-5s | ", "fss", category);
    vfprintf(stderr, format, args);
    fprintf(stderr, "\033[0m");
    va_end(args);
}

// For debugging purposes
#define fs_print_debug(...) fs_red_printf("debug", __VA_ARGS__)
#define fs_print_aicam(...) fs_cat_printf("aicam", __VA_ARGS__)
#define fs_print_ldws(...) fs_cat_printf("ldws", __VA_ARGS__)
#define fs_print_od(...) fs_cat_printf("od", __VA_ARGS__)
#define fs_print_lpr(...) fs_cat_printf("lpr", __VA_ARGS__)
#define fs_print_fcws(...) fs_cat_printf("fcws", __VA_ARGS__)
#define fs_print_hmws(...) fs_cat_printf("hmws", __VA_ARGS__)
#define fs_print_pcws(...) fs_cat_printf("pcws", __VA_ARGS__)
#define fs_print_ssws(...) fs_cat_printf("ssws", __VA_ARGS__)

// Print function for publicly visible messages
#define PRINT_AICAM fs_print_aicam

#ifdef __cplusplus
}
#endif // __cplusplus

/**************************************************************************
 *							Debugging Settings
 **************************************************************************/
#define FS_LIB_MODE_DEBUG 0
#define FS_LIB_MODE_RELEASE 1

#if defined(FS_LIB_MODE) && FS_LIB_MODE == FS_LIB_MODE_DEBUG
#define DEBUG_MODE FS_TRUE
#define DEBUG_EXT_IMG_MANAGER FS_DISABLE

#define DEBUG_LDWS FS_DISABLE
#define DEBUG_OD FS_ENABLE // Always enable (useful for Dteg debugging)
#define DEBUG_FCWS FS_DISABLE
#define DEBUG_HMWS FS_DISABLE
#define DEBUG_PCWS FS_DISABLE
#define DEBUG_SSWS FS_DISABLE
#else
//! --- DO NOT EDIT BELOW THIS LINE ---
#define DEBUG_MODE FS_FALSE
#define DEBUG_EXT_IMG_MANAGER FS_DISABLE

#define DEBUG_LDWS FS_DISABLE
#define DEBUG_OD FS_DISABLE
#define DEBUG_FCWS FS_ENABLE
#define DEBUG_HMWS FS_DISABLE
#define DEBUG_PCWS FS_DISABLE
#define DEBUG_SSWS FS_DISABLE
//! --- DO NOT EDIT ABOVE THIS LINE ---
#endif // FS_LIB_MODE

#define DEBUG_DUMMY(...) NULL

#if DEBUG_MODE == FS_ENABLE
#define PRINT_DEBUG fs_print_debug
#else
#define PRINT_DEBUG DEBUG_DUMMY
#endif // DEBUG_MODE -> PRINT_DEBUG

#if DEBUG_LDWS == FS_ENABLE
#define PRINT_LDWS fs_print_ldws
#else
#define PRINT_LDWS DEBUG_DUMMY
#endif // DEBUG_LDWS

#if DEBUG_OD == FS_ENABLE
#define PRINT_OD fs_print_od
#else
#define PRINT_OD DEBUG_DUMMY
#endif // DEBUG_OD

#if DEBUG_OD == FS_ENABLE
#define PRINT_LPR fs_print_lpr
#else
#define PRINT_LPR DEBUG_DUMMY
#endif // DEBUG_OD

#if DEBUG_FCWS == FS_ENABLE
#define PRINT_FCWS fs_print_fcws
#else
#define PRINT_FCWS DEBUG_DUMMY
#endif // DEBUG_FCWS

#if DEBUG_HMWS == FS_ENABLE
#define PRINT_HMWS fs_print_hmws
#else
#define PRINT_HMWS DEBUG_DUMMY
#endif // DEBUG_HMWS

#if DEBUG_PCWS == FS_ENABLE
#define PRINT_PCWS fs_print_pcws
#else
#define PRINT_PCWS DEBUG_DUMMY
#endif // DEBUG_PCWS

#if DEBUG_SSWS == FS_ENABLE
#define PRINT_SSWS fs_print_ssws
#else
#define PRINT_SSWS DEBUG_DUMMY
#endif // DEBUG_SSWS

/**************************************************************************
 *						Security Check Defines
 *	 !!! Developers Must generate new key before release library !!!!
 * STR_CERTIFICATION : MD5 Hash Code of "STR_TARGET_SYSTEM".
 * Use Notepad++ or https://www.convertstring.com/ko/Hash/MD5
 **************************************************************************/

#define STR_TARGET_SYSTEM   "FTA-AICAM"
#define STR_CERTIFICATION   "538D2EFC3B775A7C89B1BFC39F4E8AC7"
#define CRYPTO_K	        "89B1BFC39F4E8AC7"
#define FREEZE_WARNING_SIGN 1024

/**************************************************************************
 *						Security Check Functions
 **************************************************************************/
#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

int               CheckSecurityStrings(const char *certification_string, const char *model_string);


static inline void print_assert_msg(const char *message)
{
    PRINT_AICAM("Assertion failed: %s - Contact FS for details.\n", message);
}

int aes_encrypt(unsigned char *plaintext, int plaintext_len, unsigned char *key, unsigned char *iv, unsigned char *ciphertext);
int aes_decrypt(unsigned char *ciphertext, int ciphertext_len, unsigned char *key, unsigned char *iv, unsigned char *plaintext);

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // !__FS_SECURITY_H__
