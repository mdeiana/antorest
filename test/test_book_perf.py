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
outcomes = {}

def book_day_sync(self: 'Controller', *args):
    global counter
    self.driver.execute_script('clk(16);')
    counter += 1

def book_day_async(self: 'Controller', *args):
    global counter
    self.driver.execute_async_script('clk(16);'
                                     'arguments[arguments.length - 1]();')
    counter += 1

def countdown_th_interval(self: 'Controller', *args):
    global counter
    triggered = False
    self.driver.set_script_timeout(6000)
    logger.debug('countdown_th started')
    script = """ff(document.querySelector('li[i="CGUR"]'));"""
    self.driver.execute_script(script)

    self.driver.execute_script('window.Counter = 0;')
    script = (
        "const repeater = () => {"
            "clk(16); window.Counter++;};"
        "window.Interv_ID = setInterval(repeater);"
        "arguments[arguments.length - 1]();"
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
            logger.info('script ran')
        if seconds_to_target <= -0.3:
            counter = self.driver.execute_async_script(         #type: ignore
                'clearInterval(window.Interv_ID);'
                'arguments[arguments.length - 1](window.Counter);')
            logger.info(f'counter type: {type(counter)}')
            logger.info(f'counter value: {counter}')
            self.stop_thread('countdown')
            return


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
    
    @classmethod
    def tearDownClass(cls) -> None:
        global outcomes
        logger.info('=============================================')
        logger.info('\t\tOutcomes:')
        for key, value in outcomes:
            logger.info(f'{key}: {value} operations')
        logger.info('=============================================')

    def test_book_day_sync(self):
        global counter, outcomes
        self.controller.book_day = MethodType(book_day_sync, self.controller)
        logger.info('book_day_sync: calling controller.schedule_task()')
        self.controller.schedule_task()

        input('press Enter when finished')
        self.controller.unschedule_task()
        logger.info(f'made {counter} requests')
        outcomes['sync'] = counter

    def test_book_day_async(self):
        global counter, outcomes
        self.controller.book_day = MethodType(book_day_async, self.controller)
        logger.info('book_day_async: calling controller.schedule_task()')
        self.controller.schedule_task()

        input('press Enter when finished')
        self.controller.unschedule_task()
        logger.info(f'made {counter} requests')
        outcomes['async'] = counter

    def test_book_day_interval(self):
        global counter, outcomes
        self.controller.countdown_th = MethodType(countdown_th_interval,
                                                  self.controller)
        logger.info('book_day_interval: calling controller.schedule_task()')
        self.controller.schedule_task()

        input('press Enter when finished')
        self.controller.unschedule_task()
        logger.info(f'made {counter} requests')
        outcomes['interval'] = counter

    
if __name__ == '__main__':
    unittest.main()