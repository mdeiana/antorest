#type: ignore
import logging
import unittest
import datetime
from unittest.mock import MagicMock, patch

from antorest.antorest import AntoRest, RootLayout

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestCreds(unittest.TestCase):
    """ def setUp(self):
        self.patcher = patch('antorest.driver.Controller')
        self.MockControllerClass = self.patcher.start()

        app = AntoRest()
        app.run()

        self.mock_controller = app.root.controller

    def tearDown(self) -> None:
        self.patcher.stop()
    """

    def test_rootlayout_signals(self):
        def trigger_callback(callback):
            logger.info('controller.schedule_task called')
            callback()

        def mock_callback():
            logger.info('callback was called')

        with patch('antorest.driver.Controller',
                   autospec=True) as MockController:
            mock_inst = MockController.return_value
            mock_inst.schedule_task.side_effect = trigger_callback

            #app = AntoRest()
            #app.run()
            root = RootLayout()
            assert root is not None
            assert root.controller is not None
            assert root.controller is mock_inst

            target_date = datetime.datetime(2026, 3, 21, 0, 0)
            root.target_date = target_date
            root.date.date_is_valid = True
            root.toggle_task_scheduled()
            assert root.curr_layout == 'creds'
            assert root.task_is_scheduled is False
            assert root.buttons.children[0].text == 'Prenota!'
            root.toggle_creds_menu()
            #root.toggle_task_scheduled()

            # Assertions
            #root.controller.schedule_task.assert_called_once()
            root.controller.schedule_task.assert_called()
            root.controller.unschedule_task.assert_called_once()
            assert root.curr_layout == 'buttons'





            #root.controller.schedule_task(mock_callback)
            #old_mock_inst = app.root.controller
            #assert mock_inst is old_mock_inst

            #mock_inst.schedule_task.assert_called_once()
            #mock_inst.schedule_task.side_effect = trigger_callback

            """ if mock_inst.schedule_task.called:
                args, kwargs = mock_inst.schedule_task.call_args
                args[0]()
                logger.info('test: controller.schedule_task called')
            """


if __name__ == '__main__':
    unittest.main()