#include <opencv2/opencv.hpp>

typedef struct DisplayParamsStruct
{
    char* video_path;
    cv::Mat frame;
    cv::Mat resized_frame;

    cv::VideoCapture video;

    double current_frame_cnt;
    int total_frame_cnt;
    int frame_cnt;
    int initalized;
    int play_flg; // 0 is pause, 1 is play
    int display_flg; //0 is off, 1 is on


} DisplayParams;
