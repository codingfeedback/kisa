#ifndef __SIMULATOR_DISPLAY_H__
#define __SIMULATOR_DISPLAY_H__


#include "simulator_ui.h"
#include "simulator_structure.h"
#include <opencv2/opencv.hpp>


/*
 for display input & control
*/

#define DISPLAY_IO_SKIP_FRAME			100
#define DISPLAY_IO_SINGLE_FRAME			1
#define DISPLAY_IO_WAITKEY				10
#define DISPLAY_IO_SET_FRAME            5000

#define DISPLAY_IO_KEY_END				'z'
#define DISPLAY_IO_KEY_BACK_SKIP_FRAME  'q'
#define DISPLAY_IO_KEY_FORTH_SKIP_FRAME 'e'
#define DISPLAY_IO_KEY_GOTO_SET_FRAEM   'g'
#define DISPLAY_IO_KEY_NEXT_FRAME		'd'
#define DISPLAY_IO_KEY_PREV_FRAME		'a'
#define DISPLAY_IO_KEY_PAUSE_FRAME		's'
#define DISPLAY_IO_KEY_PLAY_FRAME		'w'
#define DISPLAY_IO_KEY_DISPLAY_ONOFF    'x'


/*
 for display output
*/
#define DISPLAY_IO_END     0
#define DISPLAY_IO_NORMAL  1
#define DISPLAY_IO_ERROR   2


int init_disp(const char* video_path);

cv::Mat get_current_frame();
double get_current_frame_cnt();
int diplay_process();
int get_frame_cnt();


#endif // __SIMULATOR_DISPLAY_H__