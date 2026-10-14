"""Loopback review API for generated events; no automatic FIR submission."""
from flask import Flask,jsonify
from events import EventStore
def create_app(database='output/events.sqlite'):
    app=Flask(__name__);store=EventStore(database)
    @app.get('/health')
    def health():return jsonify(status='ok',mode='review_only')
    @app.get('/api/events')
    def events():return jsonify(events=store.all(),review_required=True)
    @app.get('/')
    def home():return '<h1>Traffic event review</h1><p>Public reference implementation. All events need human review.</p><a href="/api/events">Open review events</a>'
    return app
if __name__=='__main__':create_app().run(host='127.0.0.1',port=8082,debug=False)
