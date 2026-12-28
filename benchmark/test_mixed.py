import unittest

from mixed import LOCAL, SONNET, check_models, roles


class MixedRoutingTest(unittest.TestCase):
    def test_each_phase(self):
        for mode, parent, worker in (("mixed", LOCAL, SONNET), ("sonnet_parent", SONNET, LOCAL)):
            with self.subTest(mode=mode):
                self.assertEqual(roles(mode), (parent, worker))
                details = dict(orchestrator=parent, workers=[dict(model=worker) for _ in range(6)])
                events = [dict(model=model, purpose=phase, usage={}) for phase, model in
                          (("planning", parent), ("worker", worker), ("retry", worker), ("diagnosis", parent),
                           ("follow-up", worker), ("synthesis", parent))]
                run = dict(mode=mode, details=details, events=events)
                check_models(run)
                for event in events:
                    correct = event["model"]
                    event["model"] = parent if correct == worker else worker
                    with self.assertRaises(AssertionError):
                        check_models(run)
                    event["model"] = correct

    def test_unknown_mode(self):
        with self.assertRaises(ValueError):
            roles("unknown")
