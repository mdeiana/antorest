import pstats
import logging
import unittest
import cProfile
import datetime
from types import MethodType
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

if TYPE_CHECKING:
    from antorest.driver import Controller

counter: int = 0

def book_day_sync(self: 'Controller', *args):
    global counter
    self.driver.execute_script('clk(16);')
    counter += 1

def book_day_async(self: 'Controller', *args):
    global counter
    self.driver.execute_script('clk(16); arguments[arguments.length - 1]();')
    counter += 1

def countdown_th_interval(self: 'Controller', *args):
    global counter
    triggered = False
    logger.debug('countdown_th started')
    script = """ff(document.querySelector('li[i="CGUR"]'));"""
    self.driver.execute_script(script)

    self.driver.execute_script('window.Counter = 0;')
    script = (
        "window.sel_callback = arguments[arguments.length - 1];"
        "const repeater = () => {"
            "clk(16); window.Counter++;};"
        "window.Interv_ID = setInterval(repeater);"
        )
    while True:
        if self.killswitches['countdown']:
            logger.debug('countdown_th terminating')
            return
        
        now = datetime.datetime.now()
        seconds_to_target = (self.action_date - now).total_seconds()

        if seconds_to_target <= 0.3 and not triggered:
            self.driver.execute_async_script(script)
            triggered = True
        if seconds_to_target <= -0.3:
            counter = self.driver.execute_script(
                'clearInterval(window.Interv_ID);'
                'window.sel_callback(window.Counter);')
            self.stop_thread('countdown')
            



class MockRootLayout():
    def __init__(self, *args):
        delta = datetime.timedelta(3, 150, 0, 0)
        self.target_date = datetime.datetime.now() + delta
        pass

    def property(self, arg: str):
        pass

class TestBookDayPerf(unittest.TestCase):
    def setUp(self) -> None:
        global counter
        counter = 0
        patch_prefix = 'antorest.driver.'
        patches = ['Clock', 'escape_markup']
        self.patchers = []

        for p in patches:
            patcher = patch(patch_prefix + p)
            self.patchers.append(patcher)
            patcher.start()
            self.addCleanup(patcher.stop)
    
        from antorest.driver import Controller

        root_layout = MockRootLayout()
        self.controller = Controller(root_layout)

    def test_book_day_sync(self):
        global counter
        self.controller.book_day = MethodType(book_day_sync, self.controller)
        logger.info('calling controller.schedule_task()')
        self.controller.schedule_task()

        input('press Enter when finished')
        self.controller.unschedule_task()
        logger.info(f'made {counter} requests')

    def test_book_day_async(self):
        global counter
        self.controller.book_day = MethodType(book_day_async, self.controller)
        logger.info('calling controller.schedule_task()')
        self.controller.schedule_task()

        input('press Enter when finished')
        self.controller.unschedule_task()
        logger.info(f'made {counter} requests')

    def test_book_day_interval(self):
        global counter
        self.controller.countdown_th = MethodType(countdown_th_interval,
                                                  self.controller)
        logger.info('calling controller.schedule_task()')
        self.controller.schedule_task()

        input('press Enter when finished')
        self.controller.unschedule_task()
        logger.info(f'made {counter} requests')

    
if __name__ == '__main__':
    unittest.main()