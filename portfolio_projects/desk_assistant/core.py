"""Small command and proximity supervisor. No face or voice recognition is simulated as real."""
from dataclasses import dataclass,field
import math
@dataclass
class Assistant:
    state:str='IDLE'
    range_m:float|None=None
    goal:dict|None=None
    zones:dict=field(default_factory=lambda:{'dock':(0.,0.,0.),'reception':(2.,1.,0.)})
    def range_update(self,value):
        if not isinstance(value,(float,int)) or not math.isfinite(value) or value<0:
            self.range_m=None
        else:self.range_m=float(value)
        if self.state=='NAVIGATING' and (self.range_m is None or self.range_m<.4):
            self.state='BLOCKED';self.goal=None
            return {'operation':'cancel','reason':'Proximity input unavailable or below 0.4 m'}
        return {'operation':'status','state':self.state}
    def command(self,text):
        text=text.strip().lower()
        if text in {'stop','cancel'}:self.state='IDLE';self.goal=None;return {'operation':'cancel'}
        if text=='status':return {'operation':'status','state':self.state,'range_m':self.range_m,'goal':self.goal}
        if not text.startswith('go '):return {'operation':'reject','reason':'Supported: go dock, go reception, stop, status'}
        zone=text[3:]
        if zone not in self.zones:return {'operation':'reject','reason':'Unknown mapped zone'}
        if self.state=='NAVIGATING':return {'operation':'reject','reason':'Already navigating; stop first'}
        if self.range_m is None or self.range_m<.4:self.state='BLOCKED';return {'operation':'reject','reason':'Fresh clear proximity input required'}
        x,y,yaw=self.zones[zone];self.goal={'frame_id':'map','x':x,'y':y,'yaw':yaw};self.state='NAVIGATING'
        return {'operation':'navigate','goal':self.goal}
    def finished(self,success):self.goal=None;self.state='IDLE' if success else 'BLOCKED'
