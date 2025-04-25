#include "simulator_display.h"
#include "simulator_osd.h"

DisplayParams g_display_param;

int init_disp(const char* video_path)
{
    cv::namedWindow(SIMULATOR_DISPLAY_WINDOW_NAME, cv::WINDOW_NORMAL);
    cv::resizeWindow(SIMULATOR_DISPLAY_WINDOW_NAME, AICAM_INPUT_WIDTH, AICAM_INPUT_HEIGHT);
    
    cv::VideoCapture video(video_path, cv::CAP_FFMPEG);

    if (!video.isOpened()) {
        printf("Error: Cannot open video file %s\n", video_path);
        return -1;
    }

    int total_frames = static_cast<int>(video.get(cv::CAP_PROP_FRAME_COUNT));

    g_display_param={
        .video_path= const_cast<char*>(video_path),
        .resized_frame = cv::Mat(SIMULATOR_OUTPUT_WIDTH, SIMULATOR_OUTPUT_HEIGHT, CV_8UC3),
        .video = video,
        .current_frame_cnt=0,
        .total_frame_cnt = total_frames,
        .frame_cnt=0,
        .initalized=1,
        .play_flg =1,
        .display_flg = 1,
    };
    
    return 1;
}

int update_disp(cv::Mat frame)
{

    //printf("SIMULATOR_OUTPUT_WIDTH : %d, SIMULATOR_OUTPUT_HEIGHT : %d\n", SIMULATOR_OUTPUT_WIDTH, SIMULATOR_OUTPUT_HEIGHT);

    cv::resize(frame, g_display_param.resized_frame, cv::Size(SIMULATOR_OUTPUT_WIDTH, SIMULATOR_OUTPUT_HEIGHT));
    //std::cout << g_display_param.resized_frame.rows << ":" << g_display_param.resized_frame.cols << std::endl;

    cv::namedWindow(SIMULATOR_DISPLAY_WINDOW_NAME, cv::WINDOW_NORMAL);
    cv::resizeWindow(SIMULATOR_DISPLAY_WINDOW_NAME, SIMULATOR_OUTPUT_WIDTH, SIMULATOR_OUTPUT_HEIGHT);
    if (g_display_param.display_flg)
        draw_ai_bboxes(g_display_param.resized_frame, g_display_param.current_frame_cnt, g_display_param.total_frame_cnt);
    
    cv::imshow(SIMULATOR_DISPLAY_WINDOW_NAME, g_display_param.resized_frame);

    return 1;
}

void set_video_frame(DisplayParams* g_display_param, int calc_frame_cnt) {
    g_display_param->current_frame_cnt += calc_frame_cnt;
    g_display_param->video.set(cv::CAP_PROP_POS_FRAMES, g_display_param->current_frame_cnt);
    if (!g_display_param->play_flg)
        g_display_param->frame_cnt++;
}

int key_event_handler()
{
    int wait_key = cv::waitKey(DISPLAY_IO_WAITKEY);
    if ( wait_key == DISPLAY_IO_KEY_END) 
        return DISPLAY_IO_END;
    else if (wait_key == DISPLAY_IO_KEY_FORTH_SKIP_FRAME)
    {   
        // skip frame for forth
        set_video_frame(&g_display_param, DISPLAY_IO_SKIP_FRAME);        
        
    }
    else if (wait_key == DISPLAY_IO_KEY_BACK_SKIP_FRAME)
    {   
        // skip frame for back
        set_video_frame(&g_display_param, DISPLAY_IO_SKIP_FRAME*-1);
    }
    else if (wait_key == DISPLAY_IO_KEY_NEXT_FRAME)
    {
        
        // next single frame
        set_video_frame(&g_display_param, DISPLAY_IO_SINGLE_FRAME);
    }
    else if (wait_key == DISPLAY_IO_KEY_PREV_FRAME)
    {
        // prev single frame
        set_video_frame(&g_display_param, DISPLAY_IO_SINGLE_FRAME*-1);
    }
    else if (wait_key == DISPLAY_IO_KEY_PAUSE_FRAME)
        g_display_param.play_flg = 0;

    else if (wait_key == DISPLAY_IO_KEY_PLAY_FRAME)
        g_display_param.play_flg = 1;
    else if (wait_key == DISPLAY_IO_KEY_DISPLAY_ONOFF){
        g_display_param.display_flg = !g_display_param.display_flg;
    }else if (wait_key == DISPLAY_IO_KEY_GOTO_SET_FRAEM){
        g_display_param.current_frame_cnt = DISPLAY_IO_SET_FRAME;
        
    }

    return DISPLAY_IO_NORMAL;
}

int diplay_process()
{
    if (g_display_param.initalized != 1)
    {
        printf("Error: Display not initialized\n");
        return -1;
    }
    
    if (!g_display_param.play_flg)
        g_display_param.video.set(cv::CAP_PROP_POS_FRAMES, g_display_param.current_frame_cnt-1);
    else 
        g_display_param.frame_cnt++;

    static cv::Mat tmp_frame;
    if (!tmp_frame.empty())
        update_disp(tmp_frame);
    g_display_param.video >> tmp_frame;
    cv::resize(tmp_frame, g_display_param.frame, cv::Size(AICAM_INPUT_WIDTH, AICAM_INPUT_HEIGHT));
    //cv::cvtColor(g_display_param.frame, g_display_param.frame, cv::COLOR_BGR2GRAY);
    cv::cvtColor(g_display_param.frame, g_display_param.frame, cv::COLOR_BGR2RGB);
    // channels : g_display_param.frame.channels();
    
    g_display_param.current_frame_cnt = g_display_param.video.get(cv::CAP_PROP_POS_FRAMES);

    if (g_display_param.frame.empty())
        return DISPLAY_IO_ERROR;

    int key_ret = key_event_handler();


    
    return key_ret;
}

cv::Mat get_current_frame()
{   
    return g_display_param.frame;
}

double get_current_frame_cnt()
{   
    return g_display_param.current_frame_cnt;
}

int get_frame_cnt()
{
    return g_display_param.frame_cnt;
}
