#include "simulator/ui/simulator_display.h"
#include "fs_aicam.h"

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

#define VIDEO_PATH_JYB "/Volumes/sub_drive/Datasets/dlpr/videos/250213/181000.mp4"

// #define VIDEO_PATH_GBK R"(D:\gbk\datasets\finetree\dlpr\250218\153000.mp4)"
// #define VIDEO_PATH_JYB R"(D:\TestVideos\finetree2024\20240516\InnovationLab_B3\clip_0.mp4)"

#define VIDEO_PATH VIDEO_PATH_JYB



int main(void){

    cv::utils::logging::setLogLevel(cv::utils::logging::LOG_LEVEL_SILENT);  // opencv log
    
    if (init_disp(VIDEO_PATH) != 1)
        return -1;
    
    FsAICamIO aicam_io = {0,};

    
    // frame.format = FS_VIDEO_FORMAT_
    
    sprintf(aicam_io.ai_model_dir, "../FS_DLPR/fs_model/trt");
    sprintf(aicam_io.certification_string, "538D2EFC3B775A7C89B1BFC39F4E8AC7");
    sprintf(aicam_io.model_string, "FTA-AICAM");
    
    __FsAICamInit(&aicam_io);
    cv::Mat frame;

    FsVideoFrame send_frame;
    send_frame.w = AICAM_INPUT_WIDTH;
    send_frame.h = AICAM_INPUT_HEIGHT;
    int frame_cnt = 0;
    int last_inference_frame = 0;
    
    while(1){
        
        frame_cnt = get_frame_cnt();
        
        int ret = diplay_process();

        if (( frame_cnt % 3 == 0)  && (frame_cnt != last_inference_frame )) {
            frame = get_current_frame();
            send_frame.data = frame.data;
            // __FsAICamProcess(&send_frame, &aicam_io);
            last_inference_frame = frame_cnt;
        }
        
        
        if (ret != DISPLAY_IO_NORMAL)
            break;

    }
    
    return 1;
}