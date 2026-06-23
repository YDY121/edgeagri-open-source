YOLO tomato disease demo cases

phone_raw_images: copy these original images to your phone, open them full screen, and let the Raspberry Pi camera capture them.
paper_annotated_results: model output images with boxes, useful for paper and competition slides.

Tips:
1. Use phone full brightness.
2. Keep the phone screen parallel to the camera.
3. Let the leaf fill most of the camera view.
4. Use raw images for camera testing; annotated images are for reports.

00_Tomato_Bacterial_Spot.jpg -> 番茄细菌性斑点病 | model: Tomato_Bacterial_Spot | conf: 0.9987
01_Tomato_Early_blight.jpg -> 番茄早疫病 | model: Tomato_Early_blight | conf: 0.819
02_Tomato_Late_blight.jpg -> 番茄晚疫病 | model: Tomato_Early_blight | conf: 0.8985
03_Tomato_Leaf_Mold.jpg -> 番茄叶霉病 | model: Tomato_Leaf_Mold | conf: 0.9271
04_Tomato_Septoria_leaf_spot.jpg -> 番茄斑枯病 | model: Tomato_Septoria_leaf_spot | conf: 0.9752
05_Tomato_Spider_mites_Two_spotted_spider_mite.jpg -> 番茄二斑叶螨 | model: Tomato_Spider_mites_Two_spotted_spider_mite | conf: 0.8861
06_Tomato_Target_Spot.jpg -> 番茄靶斑病 | model: Tomato_Target_Spot | conf: 0.9624
07_Tomato_Yellow_Leaf_Curl_Virus.jpg -> 番茄黄化曲叶病毒 | model: Tomato_Yellow_Leaf_Curl_Virus | conf: 0.9549
08_Tomato_healthy.jpg -> 番茄健康 | model: Tomato_healthy | conf: 0.8985
09_Tomato_mosaic_virus.jpg -> 番茄花叶病毒 | model: Tomato_mosaic_virus | conf: 0.872