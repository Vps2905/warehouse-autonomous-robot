"""Text/mock smoke path plus optional local Whisper → Ollama → Kokoro adapters."""
import argparse,json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlparse
def reply(text,model,host='http://127.0.0.1:11434'):
    if urlparse(host).hostname not in {'127.0.0.1','localhost','::1'}:raise ValueError('Only a loopback Ollama host is allowed by this reference')
    payload=json.dumps({'model':model,'messages':[{'role':'system','content':'You are a concise desk assistant. You only reply; you do not control a robot or execute commands.'},{'role':'user','content':text}],'stream':False}).encode()
    request=Request(host.rstrip('/')+'/api/chat',data=payload,headers={'Content-Type':'application/json'},method='POST')
    with urlopen(request,timeout=60) as response:return json.load(response)['message']['content']
def main():
    p=argparse.ArgumentParser();p.add_argument('--text',default='Explain what this robot can do.');p.add_argument('--model',default='qwen2.5:3b');p.add_argument('--audio',type=Path);p.add_argument('--whisper-weights',type=Path);p.add_argument('--speak',action='store_true');p.add_argument('--output',type=Path,default=Path('reply.wav'));p.add_argument('--mock',action='store_true');a=p.parse_args()
    transcript=a.text
    if a.audio and not a.mock:
        if not a.whisper_weights or not a.whisper_weights.is_file():p.error('Provide existing local Whisper weights with --whisper-weights')
        import whisper
        transcript=whisper.load_model(str(a.whisper_weights)).transcribe(str(a.audio))['text']
    answer='Mock response: I can explain the prototype; motion uses the separate approved command router.' if a.mock else reply(transcript,a.model)
    if a.speak and not a.mock:
        from kokoro import KPipeline
        import numpy as np
        import soundfile as sf
        pieces=[audio for _,_,audio in KPipeline(lang_code='a')(answer,voice='af_heart')]
        if pieces:sf.write(str(a.output),np.concatenate(pieces),24000)
    print(json.dumps({'mode':'mock_no_model_inference' if a.mock else 'local_model_request','transcript':transcript,'reply':answer,'motion_control':False},indent=2))
if __name__=='__main__':main()
