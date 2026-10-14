import json
from core import Assistant
if __name__=='__main__':
    bot=Assistant()
    cases=[('go reception',bot.command('go reception')),('range 1.2 m',bot.range_update(1.2)),('go reception',bot.command('go reception')),('range 0.2 m',bot.range_update(.2)),('stop',bot.command('stop'))]
    print(json.dumps({'scope':'synthetic inputs; no physical robot connected','steps':[{'input':a,'result':b} for a,b in cases]},indent=2))
