#ifndef __FS_TYPES_H__
#define __FS_TYPES_H__

#define FS_BOOL uint8_t
#define FS_FALSE 0
#define FS_TRUE 1

#define FS_PROCESS_SUCCESS				1
#define FS_CERTIFICATION_FAIL			0
#define FS_INITIALIZE_FAIL				-1
#define FS_TIMELOCK_EXPIRATION			-2
#define FS_GPS_CHECK_FAIL				-3

#define FS_DISABLE	0
#define FS_ENABLE	1

#define FS_REOLUTION_QHD_WIDTH		2560
#define FS_REOLUTION_QHD_HEIGHT		1440

/**************************************************************************
*							PRITN COLOR
**************************************************************************/
#define FS_COLOR_RESET 		"\x1b[0m"
#define FS_COLOR_RED		"\x1b[31m"
#define FS_COLOR_GREEN 		"\x1b[32m"
#define FS_COLOR_YELLOW 	"\x1b[33m"
#define FS_COLOR_BLUE 		"\x1b[34m"
#define FS_COLOR_MAGENTA 	"\x1b[35m"
#define FS_COLOR_CYAN 		"\x1b[36m"

/**************************************************************************
*					Type definition of Variable
**************************************************************************/
typedef char				fs_int8;
typedef short				fs_int16;
typedef int					fs_int32;
typedef long long			fs_int64;

typedef unsigned char		fs_uint8;
typedef unsigned short		fs_uint16;
typedef unsigned int		fs_uint32;
typedef unsigned long long	fs_uint64;

typedef float				fs_float;
typedef double				fs_double;

/**************************************************************************
*					Type definition of Struct
**************************************************************************/
typedef struct FsNetBoxStruct {
	int cls;
	float conf;
	int x;
	int y;
	int w;
	int h;
} FsNetBox;

typedef struct FsRectStruct {
	int x;
	int y;
	int w;
	int h;
} FsRect;

typedef struct FsPointStruct {
	int x;
	int y;
} FsPoint;

typedef struct FsPointStructFloat {
	float x;
	float y;
} FsPointF;

typedef struct RtCoordStruct
{
	int rho;
	int theta;
	int votes;
} RtCoord;

typedef struct FsCameraInfoStruct {
	int horizon_y_pixel;
	int bonnet_y_pixel;
	int front_camera_height;
} FsCameraInfo;

typedef struct __FsRescaleMsg
{
    int src_x, src_y, src_w, src_h;
    int dst_x, dst_y, dst_w, dst_h;
} FsRescaleMsg;

/**************************************************************************
*					definition of Const
**************************************************************************/
#define FS_PI			3.14159265f
#define FS_PI_2			1.57079632f
#define FS_180_DIV_PI	57.2957795131f

#if !defined(INT_TYPES_DEFINED) && !defined(UINT8_TYPE_DEFINED)
typedef unsigned char uint8_t;
#define UINT8_TYPE_DEFINED
#endif

#endif // !__FS_TYPES_H__
