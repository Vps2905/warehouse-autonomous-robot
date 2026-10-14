"""Optional local-video/RTSP tracking adapter; model weights supplied by the operator."""
import argparse,time
from pathlib import Path
from events import Sample,EventEngine,EventStore
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--weights',type=Path,required=True);p.add_argument('--source',required=True);p.add_argument('--camera-id',default='camera-01');p.add_argument('--database',default='events.sqlite');p.add_argument('--line-y',type=float,default=100.);a=p.parse_args()
    if not a.weights.is_file():p.error('Provide an existing local .pt model file. No automatic weights download is performed here.')
    from ultralytics import YOLO
    model=YOLO(str(a.weights));engine=EventEngine(line_y=a.line_y);store=EventStore(a.database)
    started=time.monotonic()
    # BoT-SORT is selected explicitly, regardless of the package default tracker.
    for result in model.track(source=a.source,stream=True,persist=True,tracker='botsort.yaml',verbose=False):
        boxes=result.boxes
        if boxes is None or boxes.id is None:continue
        now=time.monotonic()-started
        for xyxy,tid,conf,cls in zip(boxes.xyxy.cpu().tolist(),boxes.id.cpu().tolist(),boxes.conf.cpu().tolist(),boxes.cls.cpu().tolist()):
            x1,y1,x2,y2=xyxy
            s=Sample(a.camera_id,int(tid),now,(x1+x2)/2,(y1+y2)/2,float(conf),model.names[int(cls)])
            store.save(engine.process(s))
