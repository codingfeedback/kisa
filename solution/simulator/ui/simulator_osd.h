#ifndef __SIMULATOR_OSD_H__
#define __SIMULATOR_OSD_H__


#include "simulator_ui.h"
#include <opencv2/opencv.hpp>

int draw_ai_bboxes(cv::Mat frame, int cur_frame_cnt, int total_frame_cnt);

#endif // __SIMULATOR_DISPLAY_H__