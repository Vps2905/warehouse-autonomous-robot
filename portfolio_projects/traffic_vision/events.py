"""Review-event logic for tracked detections. Image-plane units; no legal decisions."""
from dataclasses import dataclass
import hashlib,json,math,sqlite3
@dataclass(frozen=True)
class Sample:
    camera_id:str
    track_id:int
    timestamp_s:float
    x:float
    y:float
    confidence:float
    label:str='vehicle'
    def __post_init__(self):
        if not self.camera_id or not isinstance(self.track_id,int):raise ValueError('Camera and integer track id required')
        if not all(math.isfinite(v) for v in [self.timestamp_s,self.x,self.y,self.confidence]) or not 0<=self.confidence<=1:raise ValueError('Finite sample and confidence in [0,1] required')
class EventEngine:
    def __init__(self,line_y=100.,min_confidence=.5,minimum_dy=5.,max_gap_s=2.):
        self.line_y=line_y;self.min_confidence=min_confidence;self.minimum_dy=minimum_dy;self.max_gap_s=max_gap_s
        self.previous={};self.seen=set()
    def process(self,s):
        if s.confidence<self.min_confidence:return []
        key=(s.camera_id,s.track_id);prev=self.previous.get(key);self.previous[key]=s
        if prev is None:return []
        dt=s.timestamp_s-prev.timestamp_s
        if dt<=0:self.previous[key]=prev;raise ValueError('Track timestamps must increase')
        if dt>self.max_gap_s:
            self.seen.difference_update({item for item in self.seen if item[:2]==key});return []
        events=[];dy=s.y-prev.y
        kinds=[]
        if (prev.y<self.line_y<=s.y) or (s.y<self.line_y<=prev.y):kinds.append('line_crossing')
        if dy/dt < -self.minimum_dy:kinds.append('wrong_direction_candidate')
        for kind in kinds:
            episode=(*key,kind)
            if episode in self.seen:continue
            self.seen.add(episode)
            identity=f'{s.camera_id}:{s.track_id}:{kind}:{s.timestamp_s}'
            events.append({'event_id':hashlib.sha256(identity.encode()).hexdigest()[:20],'camera_id':s.camera_id,'track_id':s.track_id,'timestamp_s':s.timestamp_s,'kind':kind,'label':s.label,'confidence':s.confidence,'image_velocity_y_px_s':dy/dt,'review_required':True,'evidence_image':None,'scope':'public_reference_demo'})
        return events
class EventStore:
    def __init__(self,path):
        self.path=str(path)
        with sqlite3.connect(self.path) as c:c.execute('CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
    def save(self,events):
        with sqlite3.connect(self.path) as c:c.executemany('INSERT OR IGNORE INTO events VALUES (?,?)',[(e['event_id'],json.dumps(e)) for e in events])
    def all(self):
        with sqlite3.connect(self.path) as c:return [json.loads(row[0]) for row in c.execute('SELECT payload FROM events ORDER BY rowid')]
