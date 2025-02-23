#ifndef __FS_OD_H__
#define __FS_OD_H__

#include "fs_aicam.h"
#include "internal/security/fs_security.h"
#include "fs_od_setting.h"

#if FS_PROGRAM_ENV == ENV_NOVATEK   
#include "../novatek/fs_novatek_od.h"
#endif
#include "fs_od_type.h"

#ifdef __cplusplus
extern "C"
{
#endif // __cplusplus

#if DEBUG_MODE == FS_TRUE
	char *get_hs_class_name(int class_id);
#endif
	void __FsOdApplyDynamicRoi(FsOdParams *od_params);
	int __FsOdInit(FsOdParams *od_params, char *ai_model_dir);
	int __FsOdDeinit(FsOdParams *od_params);
	int __FsOdClearBuffer(FsOdParams *od_params);
	int __FsOdEngine(FsVideoFrame* y_buf, FsOdParams *od_params);
	

#ifdef __cplusplus
}
#endif // __cplusplus

#endif // !__FS_OD_H__
