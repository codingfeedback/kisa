## FINETREE AI CAM Project

🚀 Kick-off Date  : **Feburary.20/2025**  
🚀 First-release  : **TBD**  
🚀 Target Board   : **AMBARELLA CV2**  

## USAGE
**A,D** : 1 frame prev/next  
**E,R** : (100) frame prev/next  
**S,W** : Stop/Start frame  

## Detection Classes
```c
typedef enum FsAICamClassEnum {
    FS_AICAM_CLASS_PERSON           = 0,
    FS_AICAM_CLASS_FACE             = 1,
    FS_AICAM_CLASS_VEHICLE          = 2,
    FS_AICAM_CLASS_BUS              = 3,
    FS_AICAM_CLASS_TRUK             = 4,
    FS_AICAM_CLASS_MOTORCYCLE       = 5,
    FS_AICAM_CLASS_LICENSE_PLATE    = 6,
} FsAICamClass;
```

## TODO
⬜️✅  **Please use this, Please Use English**

✅ **Develop video player (JYB Feb.20/25)**  
⬜️ **Create AICam IO Struct file**  
⬜️ **Collecting dataset**   
⬜️ **Train ultralytics yolov8s**  
