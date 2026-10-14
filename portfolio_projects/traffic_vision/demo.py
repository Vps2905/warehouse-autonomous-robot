import argparse,json
from pathlib import Path
from events import Sample,EventEngine,EventStore
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=ROOT/'sample_tracks.json');p.add_argument('--output',type=Path,default=ROOT/'output');a=p.parse_args()
    rows=json.loads(a.input.read_text());engine=EventEngine();events=[]
    for row in rows:events.extend(engine.process(Sample(**row)))
    a.output.mkdir(parents=True,exist_ok=True)
    store=EventStore(a.output/'events.sqlite');store.save(events)
    packet={'scope':'synthetic replay; human review required','input_samples':len(rows),'new_events':len(events),'events':events}
    (a.output/'review_packet.json').write_text(json.dumps(packet,indent=2))
    print(json.dumps(packet,indent=2))
