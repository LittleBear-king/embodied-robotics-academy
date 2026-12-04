import unittest
from copy import deepcopy
from propagation import fixture, recipients

class PropagationTest(unittest.TestCase):
    def test_directions_and_isolation(self):
        whole=("branch","branch-mate","host","leaf","mirror","one-way")
        branch=("branch","branch-mate","leaf")
        expected={"host":whole,"mirror":whole,"branch":branch,"branch-mate":branch,
                  "leaf":("leaf",),"one-way":("one-way",),"sealed":("sealed",),
                  "unbound":("unbound",),"same-path":("same-path",)}
        data=fixture()
        self.assertEqual(set(data["origins"]),set(expected))
        for source,wanted in expected.items():
            with self.subTest(source=source):
                self.assertEqual(recipients(data["mounts"],source),wanted)

    def test_paths_and_namespaces_do_not_create_edges(self):
        mounts=fixture()["mounts"]
        edited=deepcopy(mounts)
        for m in edited:
            m.update(path="/same-label",space="same-space")
        self.assertEqual(recipients(mounts,"host"),recipients(edited,"host"))

    def test_rejects_bad_topology(self):
        mounts=fixture()["mounts"]
        with self.assertRaisesRegex(ValueError,"unknown origin"):
            recipients(mounts,"unknown")
        with self.assertRaisesRegex(ValueError,"duplicate object"):
            recipients(mounts+[dict(mounts[0])],"host")
        for edit,wanted in (
            ({"master_peer":"missing"},"invalid master group"),
            ({"master_peer":"H"},"invalid master group"),
            ({"kind":"private"},"isolated object"),
            ({"master_peer":None},"peer group disagrees")
        ):
            changed=deepcopy(mounts)
            changed[2].update(edit)
            with self.assertRaisesRegex(ValueError,wanted):
                recipients(changed,"host")

    def test_master_cycle_is_not_peer_symmetry(self):
        mounts=fixture()["mounts"]
        mounts[0]["master_peer"]=mounts[1]["master_peer"]="H"
        with self.assertRaisesRegex(ValueError,"cycle in master groups"):
            recipients(mounts,"host")
