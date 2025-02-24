#ifndef __FS_OD_SETTING_H__
#define __FS_OD_SETTING_H__


#define OD_NMS_THRESHOLD 0.7


/****************************************************/
/*      parameters For OBJECT DETECTION DEFINE      */
/****************************************************/
#define FSNET_OUTPUT_MAX_OBJ	5
#define FSNET_INTER_MAX_OBJ     20

#define FS_NN_ANCHORS_PER_LAYER	3

#define FS_NN_MAX_CONF 0.4f

#define MAX_CONF_VALUE	(4)	
#define MIN_CONF_VALUE	(0)	

#define FS_NN_IOU               0.5f

// #define OD_MODEL_CONF_THRESHOLD 0.40f
#define OD_MODEL_CONF_THRESHOLD {0.2f, 0.2f, 0.2f, 0.2f, 0.2f, 0.2f, 0.2f, 0.2f}
#define OD_MAXIMUM_W_SCALE      0.6f
#define OD_MODEL_DISABLED       -1
#define LPR_MODEL_DISABLED      -1
#define OD_MODEL_MIDDLE_H       972
#define OD_MODEL_MIDDLE_W       1296
#define OD_MODEL_INPUT_H        640
#define OD_MODEL_INPUT_W        640

 //#define OD_MODEL_CLASSES       4
#define OD_MODEL_CLASSES       8
// #define OD_MODEL_CLASSES 80
#define MODEL_MODE_OD           1
#endif // !__FS_OD_SETTING_H_