import unittest
from workflows.custom_commands import WorkflowManager, run_workflow, list_workflows
from voice.audio import audio_manager
from voice.text_to_speech import tts_engine

class TestWorkflowsAndVoice(unittest.TestCase):

    def test_default_workflows_exist(self):
        wfs = list_workflows()
        self.assertEqual(wfs["status"], "success")
        self.assertIn("prepare_workspace", wfs["workflows"])
        self.assertIn("trading_setup", wfs["workflows"])

    def test_workflow_execution(self):
        res = run_workflow("trading_setup")
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["workflow"], "trading_setup")
        self.assertEqual(res["steps_executed"], 2)

    def test_audio_manager_interruption(self):
        audio_manager.reset_stop()
        self.assertFalse(audio_manager.should_stop)
        audio_manager.request_stop()
        self.assertTrue(audio_manager.should_stop)

if __name__ == "__main__":
    unittest.main()
