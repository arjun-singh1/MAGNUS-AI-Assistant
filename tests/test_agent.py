import unittest
from agent.context import ConversationContext
from agent.router import intent_router
from agent.planner import TaskPlanner, SystemState
from agent.hermes_agent import HermesAgent
from app.config import AppConfig

class TestAgent(unittest.TestCase):

    def test_conversation_context(self):
        ctx = ConversationContext(max_history_turns=2)
        ctx.add_user_message("Hello 1")
        ctx.add_assistant_message("Hi 1")
        ctx.add_user_message("Hello 2")
        ctx.add_assistant_message("Hi 2")
        ctx.add_user_message("Hello 3")
        
        msgs = ctx.get_messages()
        self.assertLessEqual(len(msgs), 5)

    def test_intent_router_interrupts(self):
        self.assertTrue(intent_router.check_stop_command("stop"))
        self.assertTrue(intent_router.check_stop_command("Magnus, stop"))
        self.assertTrue(intent_router.check_stop_command("cancel"))
        self.assertTrue(intent_router.check_stop_command("never mind"))
        self.assertFalse(intent_router.check_stop_command("open chrome"))

    def test_intent_router_confirmations(self):
        self.assertTrue(intent_router.check_confirmation_response("yes"))
        self.assertTrue(intent_router.check_confirmation_response("proceed"))
        self.assertFalse(intent_router.check_confirmation_response("no"))
        self.assertFalse(intent_router.check_confirmation_response("cancel"))
        self.assertIsNone(intent_router.check_confirmation_response("what time is it?"))

    def test_planner_states(self):
        planner = TaskPlanner()
        self.assertEqual(planner.current_state, SystemState.IDLE)
        planner.set_state(SystemState.LISTENING)
        self.assertEqual(planner.current_state, SystemState.LISTENING)
        planner.set_state(SystemState.EXECUTING)
        self.assertEqual(planner.current_state, SystemState.EXECUTING)

    def test_hermes_agent_simulation_turn(self):
        cfg = AppConfig(primary_provider="simulation")
        agent = HermesAgent(app_config=cfg)
        result = agent.run_turn("open notepad")
        self.assertEqual(result["status"], "success")
        self.assertGreater(len(result["tools_executed"]), 0)
        self.assertEqual(result["tools_executed"][0]["name"], "open_application")

if __name__ == "__main__":
    unittest.main()
