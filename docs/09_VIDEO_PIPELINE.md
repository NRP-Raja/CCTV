# Video Pipeline

MVP local file; webcam later. Actual formats depend on verified codecs, not extension. Validate path/size; open capture/check; read dimensions/FPS/frame count; decode frames; preserve aspect; prepare detector input; timestamp; detect; annotate; preview/write; release in guaranteed cleanup. FPS may be invalid—document fallback or reject uncertain timing. Separate source time and wall-clock. Avoid loading entire video. Measure throughput; preview can be throttled.

Choose tested codec/container; check writer opened; release; reopen output. Test synthetic static/motion/light-change/shake and varied resolution/FPS. Use consented/licensed clips.
