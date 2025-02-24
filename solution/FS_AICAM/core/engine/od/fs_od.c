#include "fs_od.h"
#include "internal/common/fs_memory_manager.h"
#include <stdlib.h>
#if FS_PROGRAM_ENV == ENV_MACOS
#include "fs_od_inference.h"
#include <opencv2/core.hpp>
#include <opencv2/highgui.hpp>
// #include <opencv2/opencv.hpp>
#include "internal/common/fs_image_process.h"
#include <sys/time.h>

#elif FS_PROGRAM_ENV == ENV_WINDOWS
#include "fs_od_inference.h"

#include "internal/common/fs_image_process.h"
#endif // FS_PROGRAM_ENV


#if FS_PROGRAM_ENV != ENV_NOVATEK
#define HD_OK 0
#endif

int __FsOdInit(FsOdParams *od_params, char *ai_model_dir)
{
    int ret = FS_TRUE;
    _fs_memcpy(od_params->ai_model_dir, ai_model_dir, strlen(ai_model_dir));
    od_params->num_of_bboxs = 0;

#if FS_PROGRAM_ENV == ENV_MACOS
    ret= __FsOnnxOdInit(od_params);
#elif FS_PROGRAM_ENV == ENV_WINDOWS
    ret = __FsOnnxOdInit(od_params);
    //ret = __FsTrtOdInit(od_params);
#endif // FS_PROGRAM_ENV

    return ret;
}

int __FsOdDeinit(FsOdParams *od_params)
{
    int ret = FS_TRUE;

    od_params->initialized = FS_FALSE;
#if defined(__APPLE__) && defined(__MACH__)
    // ret= __FsOnnxOdDeinit(od_params);
    ret= FS_TRUE;
#elif FS_PROGRAM_ENV == ENV_WINDOWS
    //ret = __FsTrtOdDeinit(od_params);
#endif // FS_PROGRAM_ENV

    return ret;
}

int __FsOdPreprocess(FsOdParams *od_params, uint8_t *gray_in_buf, uint32_t gray_in_width, uint32_t gray_in_height,
                    uint8_t *model_input_buf, uint32_t model_input_width, uint32_t model_input_height)
{
    
    
    FsRescaleMsg msg = {0};
    msg.src_x = 0; msg.src_y = 0; msg.src_w = gray_in_width; msg.src_h = gray_in_height;
    msg.dst_x = 0; msg.dst_y = 0; msg.dst_w = model_input_width; msg.dst_h = model_input_height;


#if FS_PROGRAM_ENV == ENV_MACOS || FS_PROGRAM_ENV == ENV_WINDOWS    
  /*  cv::Mat frame(AICAM_INPUT_HEIGHT, AICAM_INPUT_WIDTH, CV_8UC1, gray_in_buf);
    cv::imshow("gray_in_buf", frame);
    cv::waitKey(0);*/

    //fs_bilinear_rescale_gray(gray_in_buf, gray_in_width, gray_in_height, model_input_buf, model_input_width, model_input_height, &msg);
    fs_bilinear_rescale_rgb(gray_in_buf, gray_in_width, gray_in_height, model_input_buf, model_input_width, model_input_height, &msg);
    // cv::Mat frame(model_input_height, model_input_width, CV_8UC1, model_input_buf);
    // cv::imshow("od input image", frame);
#endif

    return 1;
}

int compare_bbox_size(const void* a, const void* b) {
    FsNetBox* box_a = (FsNetBox*)a;
    FsNetBox* box_b = (FsNetBox*)b;

    int size_a = box_a->w * box_a->h;
    int size_b = box_b->w * box_b->h;

    return size_b - size_a;
}

// 정렬 수행
void sort_bbox_by_size(FsNetBox* bboxs, int num_of_bboxs) {
    qsort(bboxs, num_of_bboxs, sizeof(FsNetBox), compare_bbox_size);
}

int __FsOdPostprocess(FsOdParams *od_params)
{
    int ret = FS_TRUE;
    int scale_thres = OD_MAXIMUM_W_SCALE * AICAM_INPUT_WIDTH;
    sort_bbox_by_size(od_params->bboxs, od_params->num_of_bboxs);

    for (int it_od = 0; it_od < od_params->num_of_bboxs; it_od++)
    {
        FsNetBox bbox = od_params->bboxs[it_od];
        int bbox_sacle = bbox.h * bbox.w;
        //printf("%d bbox scale : %d\n", it_od, bbox_sacle);
        if (bbox.w > scale_thres)
        {
            for (int it_pop = it_od; it_pop < od_params->num_of_bboxs - 1; it_pop++)
            {
                od_params->bboxs[it_pop] = od_params->bboxs[it_pop + 1];
                
            }
            od_params->num_of_bboxs--;
            it_od--;
            // PRINT_OD(" BOX VALID WITH WIDTH MAX SCALE\n");
        }
    }

    return ret;
}

int __FsOdClearBuffer(FsOdParams *od_params)
{
    int ret = FS_TRUE;
    od_params->num_of_bboxs = 0;
    memset(od_params->bboxs, 0x00, sizeof(od_params->bboxs));
    
    return ret;
}


int __FsOdEngine(FsVideoFrame* y_buf, FsOdParams *od_params)
{   
    
    int ret = FS_TRUE;
    uint32_t input_width = 0, input_height = 0;
#if FS_PROGRAM_ENV == ENV_MACOS 
    uint8_t* model_input_buf = __FsOnnxOdGetInputBuffer(od_params, &input_width, &input_height);
#elif FS_PROGRAM_ENV == ENV_WINDOWS
    uint8_t* model_input_buf = __FsOnnxOdGetInputBuffer(od_params, &input_width, &input_height);
    //uint8_t* model_input_buf = __FsTrtOdGetInputBuffer(od_params, &input_width, &input_height);
#endif
#if FS_PROGRAM_ENV != ENV_NOVATEK
    unsigned char* source_image = (unsigned char*)y_buf->data;
        
    if (FS_TRUE != __FsOdPreprocess(od_params, source_image, AICAM_INPUT_WIDTH, AICAM_INPUT_HEIGHT,(uint8_t*)model_input_buf, input_width, input_height))
    {
        PRINT_OD("OD Preprocess failed.\n");
        return ret;
    }
#endif

    
#if FS_PROGRAM_ENV == ENV_NOVATEK    
    ret &= __FsNvtOdEngine(od_params, y_buf);
#elif FS_PROGRAM_ENV == ENV_MACOS 
    // Inference
    ret &= __FsOnnxOdEngine(od_params);
#elif FS_PROGRAM_ENV == ENV_WINDOWS
    ret &= __FsOnnxOdEngine(od_params);
    //ret &= __FsTrtOdEngine(od_params);
#endif // FS_PROGRAM_ENV
    __FsOdPostprocess(od_params);
    if (FS_TRUE != ret)
        PRINT_OD("OD inference failed.\n");


    return ret;
}
