"""Offline event-time replay. All timestamps synthetic integer milliseconds."""
import codecs
import json

CASES = {
    # queue, prefill-and-sample, (client arrival, content bytes) sequence, paint period
    "base": (20, 30, [(12, b""), (55, "鸭".encode()), (70, b"!")], 16),
    "queue": (100, 30, [(12, b""), (135, "鸭".encode())], 16),
    "buffer": (20, 30, [(12, b""), (129, "鸭".encode())], 16),
    "split": (20, 30, [(12, b""), (55, bytes.fromhex("e9")), (70, bytes.fromhex("b8ad"))], 16),
    "empty": (20, 30, [(12, b""), (55, b" ")], 16),
}

def run(key):
    q,p,arrivals,frame = CASES[key]
    decode = codecs.getincrementaldecoder("utf-8")(errors="strict")
    body = ""
    present = None
    for t,raw in arrivals:
        body += decode.decode(raw)
        if present is None and any(not c.isspace() for c in body):
            present = t
    decode.decode(b"", final=True)
    # Client origin at click=0. Server origin at admission; offset intentionally unknown.
    # Treat raw entries as application-content fragments AFTER an abstract stream adapter,
    # not HTTP packets or valid raw SSE frames. Empty entry models control metadata.
    return dict(client_first_event=arrivals[0][0], server_queue=q,
                server_first_sample=q+p, client_text_ready=present,
                client_mock_frame=None if present is None else ((present+frame-1)//frame)*frame,
                result=body)
if __name__=="__main__":
    print(json.dumps({k:run(k) for k in CASES}, indent=2, ensure_ascii=False))
