import sys
import time
import logging
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch, mock_open, ANY

from antorest.config import creds_path

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class TestCredsCheck(unittest.TestCase):
    def setUp(self) -> None:
        self.patchers = []

        # patch selenium modules
        self.mock_selenium = MagicMock()
        selenium_keys = [
            'selenium.webdriver.common.by',
            'selenium.webdriver.chrome.options',
            'selenium.common.exceptions',
            'selenium.webdriver.support.ui',
            'selenium.webdriver.chrome.webdriver',
            'selenium.webdriver.support'
        ]
        patch_dict = {key: self.mock_selenium for key in selenium_keys}
        self.module_patcher = patch.dict(sys.modules, patch_dict)
        self.module_patcher.start()
        self.addCleanup(self.module_patcher.stop)

        # get correct creds before patching open()
        with open(creds_path, 'r') as f:
            self.correct_creds = f.readline()+ f.readline()

        # patch Kivy stuff
        patcher = patch('antorest.driver.Clock')
        self.patchers.append(patcher)
        self.mock_kivy_clock = patcher.start()

        self.patchers.append(patch('antorest.driver.escape_markup'))


        # RootLayout patch
        patcher = patch('antorest.antorest.RootLayout', autospec=True)
        self.patchers.append(patcher)
        self.mock_rootlayout = patcher.start().return_value
        self.mock_rootlayout.target_date = datetime(2026, 3, 28, 00, 00)

        # builtins.open() patch
        mock_creds = 'uname\npassw'
        patcher = patch('builtins.open', mock_open(read_data=mock_creds))
        self.patchers.append(patcher)
        self.mocked_file = patcher.start()

        # antorest.driver selenium patches
        self.mock_webdriverwait = (patch('antorest.driver.WebDriverWait')
                                   .start().return_value)
        self.mock_ec = (patch('antorest.driver.login_outcome_is_known').start()
                   .return_value)
        
        from antorest.driver import Controller
        self.controller = Controller(self.mock_rootlayout)

        # cleanup
        def clean_all():
            for patcher in self.patchers:
                patcher.stop()
        self.addCleanup(clean_all)

    # ============================= Test routines =============================
    def test_prelim(self):
        f = open('lmao', 'r')
        content = f.readlines()
        f.close

        for line in content:
            logger.debug(line)

        self.mocked_file.assert_called_with('lmao', 'r')
        logger.debug(self.correct_creds)

    
    def test_login_outcome_check(self):
        import antorest.driver
        controller = self.controller
        controller.creds_validated = False

        mock_outcome_lmnt = MagicMock()
        mock_outcome_lmnt.get_attribute.return_value = 'permission_denied'
        assert 'permission_denied' in mock_outcome_lmnt.get_attribute('')

        self.mock_webdriverwait.until.return_value = mock_outcome_lmnt
        
        controller.start_driver()
        from antorest.driver import ErrWrongCredentials
        
        # test wrong credentials
        try:
            controller.get_to_target_page()
        except ErrWrongCredentials:
            pass

        # test throttled login
        mock_outcome_lmnt.get_attribute.return_value = 'logindisable'
        controller.get_to_target_page()
        (antorest.driver.Clock.schedule_once
         .assert_called_with)(ANY, 35)
        
        # test login confirmation not requested
        mock_outcome_lmnt.get_attribute.return_value = 'random_sh'
        mock_outcome_lmnt.text = 'TOTEM'
        controller.get_to_target_page()
        self.assertEqual(controller.driver_status,
                         'login confirmation not requested')




if __name__ == '__main__':
    unittest.main()