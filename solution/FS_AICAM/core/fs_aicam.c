#include "internal/common/fs_aicam_shared_structure.h"
#include "internal/common/fs_types.h"
#include "internal/security/fs_version_info.h"

#include "fs_aicam.h"
#include "engine/od/fs_od.h"

#if FS_PROGRAM_ENV == ENV_MACOS
#include <opencv2/core.hpp>
#include <opencv2/highgui.hpp>
#include <opencv2/imgproc.hpp>
#endif

/*
 Init functions
*/
AICamSharedParams g_shared_params = {
    .initialized = FS_FALSE,
    .security_check = FS_FALSE,
    .gps_initialized = FS_FALSE,

    .front_frame_count = -1,
    .front_init_speed = 10,

    .date_limit_set = DATE_LIMIT_STATE,
    .time_lock_set = TIME_LOCK_STATE,

    .od_params = {0},
    // .lpr_params = {0},
};

char *__FsAICamVersion(void)
{
    static char releaseVersion[256];
    /* FS_LIB_NAME & FS_LIB_VERSION is defined by Makefile */
    sprintf(releaseVersion, "%s_%s", FS_LIB_NAME, FS_LIB_VERSION);
    return releaseVersion;
}

char *__FsAICamReleaseDate(void)
{
    static char releaseDate[256];
    sprintf(releaseDate, "%s_%s", __DATE__, __TIME__);
    return releaseDate;
}

int __FsInitEngine(FsAICamIO* aicam_io)
{   
    
    int ret = FS_TRUE;
    FsOdParams* od_params = &g_shared_params.od_params;
    
    strcpy(od_params->ai_model_dir, dlpr_io->ai_model_dir); 
    
    g_shared_params.front_frame_count = 0;

#if FS_PROGRAM_ENV == ENV_WINDOWS || FS_PROGRAM_ENV == ENV_MACOS
    od_params->initialized = FS_FALSE;
    

    memcpy(od_params->ai_model_dir, aicam_io->ai_model_dir, sizeof(aicam_io->ai_model_dir));
    if (ret)
    {   
        
        ret &= __FsOdInit(od_params, lpr_params, aicam_io->ai_model_dir);

        if (ret == FS_FALSE)
            PRINT_AICAM("OD initialization failed\n");
    }
    
    
    return ret;
}


int __FsAICamInit(FsAICamIO *aicam_io)
{   
    int ret = FS_TRUE;

    if (g_shared_params.initialized == FS_TRUE)
    {
        PRINT_AICAM("*MSG from FSS* fs_aicam is Already Initialized !!! \n");
        return FS_FALSE;
    }

    if (CheckSecurityStrings(aicam_io->certification_string, aicam_io->model_string) != FS_TRUE)
    {
        print_assert_msg("Certification check failed Please Check your certification_string and model_string");
        return FS_FALSE;
    }
    
    // if(__FsSanityCheckVendorFw() != FS_TRUE)
    if (0)
    {
        print_assert_msg("Sanity check failed");
        return FS_FALSE;
    }

    if (ret)
        g_shared_params.security_check = FS_TRUE;

    // if (__FsInitEngine(aicam_io) != FS_TRUE)
    if (0)
    {
        print_assert_msg("Failed to initialize AICam Engines");
        return FS_FALSE;
    }

    if (ret)
    {
        g_shared_params.initialized = FS_TRUE;
        PRINT_AICAM("*MSG from FSS* fs_aicam Initialized !!! \n");
        PRINT_AICAM("*MSG from FSS* fs_aicam version: %s\n", __FsAICamVersion());
        PRINT_AICAM("*MSG from FSS* fs_aicam date   : %s\n", __FsAICamReleaseDate());
        if (g_shared_params.date_limit_set)
            PRINT_AICAM("*MSG from FSS* fs_aicam can be used until %d.%d.%d\n", DATE_LIMIT_YEAR, DATE_LIMIT_MONTH, DATE_LIMIT_DAY);
        else
            PRINT_AICAM("*MSG from FSS* fs_aicam Date limit is Disable\n");
        if (g_shared_params.time_lock_set)
            PRINT_AICAM("*MSG from FSS* fs_aicam Time Lock set for %d hours\n", HOW_MANY_HOURS_SET);
        else
            PRINT_AICAM("*MSG from FSS* fs_aicam Time Lock is Disable\n");
    }
    return ret;
}

int __FsAICamProcess(FsVideoFrame *p_video_frame, FsAICamIO *aicam_io)
{
    
    if (g_shared_params.initialized != FS_TRUE)
    {
        print_assert_msg("fs_aicam is not initialized yet");
        return FS_FALSE;
    }

    __FsOdClearBuffer(&g_shared_params.od_params);
    
    __FsOdEngine(p_video_frame, &g_shared_params.od_params);

    return 0;
}