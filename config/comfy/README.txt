Thumbnail workflows for ComfyUI (vc thumbs)
============================================

1. In ComfyUI, open the template for the model:
     Ming-Image 0.2  -> community quantized workflow (fits 8 GB); default engine, MIT licence
     MiniMax H3 Image -> Templates > "image_minimax_h3_image_t2i" (33B: slow on 8 GB, heavy offload)
2. Check it makes an image with a test prompt.
3. Type these markers into the node fields (whole field):
     positive prompt text  ->  {{prompt}}
     negative prompt text  ->  {{negative}}     (leave out if the workflow has none)
     width / height        ->  {{width}}  {{height}}
   Seeds are set automatically (any "seed" or "noise_seed" input).
4. Menu > Workflow > Export (API). Save as:
     config\comfy\ming_image_api.json
     config\comfy\minimax_h3_image_api.json
5. Start ComfyUI (default http://127.0.0.1:8188), then:  vc thumbs   (or the Thumbnails button in the GUI)

Without ComfyUI running, vc thumbs still makes thumbnails from the video's cover frame with the title on top.

MiniMax H3 Image is blocked by the licence gate ("minimax-h3*" in pipeline\licence.py). Read its licence
(MiniMax H3 Image Community License; local commercial use may need a licence through Comfy). If you accept it,
delete that line and set engines.thumbnails.engine to "minimax-h3-image" in config\pipeline.json.
