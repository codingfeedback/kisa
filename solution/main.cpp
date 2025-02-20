#include "simulator/ui/simulator_display.h"

#if defined(_WIN32) || defined(_WIN64)
	#include <Windows.h>
#elif defined(__APPLE__) && defined(__MACH__)
	#include <dirent.h>
	#include <stdlib.h>
#endif
#include <stdlib.h>
#include <opencv2/opencv.hpp>
#include <opencv2/core/utils/logger.hpp>

#include <iostream>
#include <opencv2/core.hpp>
#include <opencv2/highgui.hpp>

#define VIDEO_PATH_JYB "/Users/jeong-yeobin/Desktop/finetree/0213/180000.mp4"

#define VIDEO_PATH_GBK R"(D:\gbk\datasets\finetree\dlpr\250218\153000.mp4)"

#define VIDEO_PATH VIDEO_PATH_JYB

int main(void){

    cv::utils::logging::setLogLevel(cv::utils::logging::LOG_LEVEL_SILENT);  // opencv log 
    
    if (init_disp(VIDEO_PATH) != 1)
        return -1;
    
    
    cv::Mat frame;

    // HD_VIDEO_FRAME send_frame;
    // send_frame.dim.w = SIMULATOR_RESOL_QHD_WIDTH;
    // send_frame.dim.h = SIMULATOR_RESOL_QHD_HEIGHT;
    int frame_cnt = 0;
    int last_inference_frame = 0;
    
    while(1){
        
        frame_cnt = get_frame_cnt();
        
        int ret = diplay_process();

        if (( frame_cnt % 3 == 0)  && (frame_cnt != last_inference_frame )) {
            frame = get_current_frame();
            // printf("frame size: %d, %d\n", frame.cols, frame.rows);
            last_inference_frame = frame_cnt;
        }
        
        
        if (ret != DISPLAY_IO_NORMAL)
            break;

    }
    
    return 1;
}