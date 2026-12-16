import numpy as np
import onnx
from onnx import TensorProto, helper
import onnxruntime as ort


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


class Pool:
    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    def acquire(self, size):
        if self.used + size > self.limit:
            return None
        blob = bytearray(size)
        self.used += size
        return blob

    def release(self, blob):
        self.used -= len(blob)
        need(self.used >= 0, "negative charge")


def model(bias):
    x = helper.make_tensor_value_info("x", TensorProto.FLOAT, [1])
    y = helper.make_tensor_value_info("y", TensorProto.FLOAT, [1])
    b = helper.make_tensor("b", TensorProto.FLOAT, [1], [bias])
    graph = helper.make_graph([helper.make_node("Add", ["x", "b"], ["y"])],
                              "offline", [x], [y], [b])
    spec = helper.make_model(graph, ir_version=9,
                             opset_imports=[helper.make_opsetid("", 13)])
    onnx.checker.check_model(spec)
    return spec.SerializeToString()


def session(graph):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(graph, sess_options=options,
                                providers=["CPUExecutionProvider"])


def read(sess):
    return float(sess.run(["y"], {"x": np.asarray([5], dtype=np.float32)})[0][0])


def attempt(pool, graph, events):
    owned = []
    try:
        for name, size in [("workspace-1", 6), ("workspace-2", 6)]:
            blob = pool.acquire(size)
            if blob is None:
                events.append(f"reject:{name}:used={pool.used}:request={size}")
                return None
            owned.append(blob)
            del blob
            events.append(f"acquire:{name}:used={pool.used}")
        result = session(graph)
        events.append("session-open")
        return result
    finally:
        while owned:
            pool.release(owned.pop())
            events.append(f"cleanup:used={pool.used}")


def main():
    need((np.__version__, onnx.__version__, ort.__version__) ==
         ("2.3.5", "1.17.0", "1.21.0"), "pinned environment")
    previous = session(model(1.0))
    candidate_graph = model(4.0)
    need(read(previous) == 6, "previous before")
    lab = Pool(12)
    guard = lab.acquire(3)
    need(guard is not None, "guard")
    trace = []
    for _ in range(2):
        need(attempt(lab, candidate_graph, trace) is None, "expected reject")
        need(lab.used == 3 and read(previous) == 6, "isolation during reject")
    trace.append("retry-exhausted:first-cause=workspace-2")
    need(trace == [
        "acquire:workspace-1:used=9", "reject:workspace-2:used=9:request=6",
        "cleanup:used=3", "acquire:workspace-1:used=9",
        "reject:workspace-2:used=9:request=6", "cleanup:used=3",
        "retry-exhausted:first-cause=workspace-2",
    ], "independent event witness")
    lab.release(guard)
    del guard
    later = []
    probe = attempt(lab, candidate_graph, later)
    need(probe is not None and read(probe) == 9 and read(previous) == 6,
         "separate sessions")
    need(later == ["acquire:workspace-1:used=6", "acquire:workspace-2:used=12",
                   "session-open", "cleanup:used=6", "cleanup:used=0"], "retry path")
    print("\n".join(trace + ["independent-retry-after-guard-release"] + later))
    print("actual ORT CPU: previous=6 candidate=9; no publication")
    print("synthetic workspaces; not ORT allocator or target-board OOM")


if __name__ == "__main__":
    main()
