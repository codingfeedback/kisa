#include "simulator_display.h"
#include "simulator_osd.h"


const char* od_label[4] = {
    "person",
    "vehicle",
    "motor",
    "licenseplate"
};

const cv::Scalar od_color[4] = {
    cv::Scalar(0, 0, 255),   // Red
    cv::Scalar(255, 0, 0),   // Blue
    cv::Scalar(0, 165, 255), // Orange
    cv::Scalar(0, 255, 255)  // Yellow
};


int draw_ai_bboxes(cv::Mat frame, int cur_frame_cnt, int total_frame_cnt)
{
    
    char frame_buff[50];
    sprintf(frame_buff, "cur/tot : %d/%d  ", cur_frame_cnt, total_frame_cnt);
    cv::putText(frame, frame_buff, cv::Point(SIMULATOR_OUTPUT_WIDTH - SIMULATOR_OUTPUT_WIDTH/2, SIMULATOR_OUTPUT_HEIGHT - 30), cv::FONT_HERSHEY_COMPLEX, 1, cv::Scalar(255, 255, 255), 1);
    return 1;
}
