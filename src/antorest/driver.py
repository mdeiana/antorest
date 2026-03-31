""" Groups functions to automatically download and control ChromeDriver. """

import os
import sys
import time
import json
import shutil
import logging
import zipfile
import requests
import datetime
import threading
from bs4 import BeautifulSoup
from typing import TYPE_CHECKING
from urllib3.exceptions import MaxRetryError

# Type Checking import to prevent circular imports
if TYPE_CHECKING:
    from . import antorest

# Modules imports (before Kivy imports for env var config)
if __package__ is not None:
    from . import config
else:
    os.environ["KIVY_LOG_MODE"] = "MIXED"    
    import config

# Kivy imports
from kivy.clock import Clock
from kivy.utils import escape_markup

# Selenium imports
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC

# Logger config
logger = logging.getLogger(__name__)
config.disable_libs_logs_recursive(('selenium.webdriver', 'http',
                                    'requests', 'urllib3'))

# ============================== Constant Values ==============================
driver_version_page = 'https://googlechromelabs.github.io/chrome-for-testing/'
driver_dl_page = 'https://googlechromelabs.github.io/chrome-for-testing/'\
                 'known-good-versions-with-downloads.json'
login_page = 'https://vpn.ctmcagliari.it:9443/remote/login?lang=en'

creds_path = config.creds_path

# ================================== Classes ==================================
class Controller():
    """ Controller class for several routines that need to be threaded. """

    # References to Kivy objects
    root_layout: 'antorest.RootLayout'
    task_status_prop: 'property'

    # State to manage and terminate threads
    threads : dict
    killswitches : dict

    # ChromeDriver instance to share across all methods
    driver: WebDriver
    driver_status: str

    # Network statistics
    server_clock_biases = []
    latencies = []

    # Other state
    username : str
    password : str
    creds_validated : bool
    target_date : tuple
    action_date : datetime.datetime
    
    def __init__(self, root_layout):
        self.root_layout = root_layout
        self.task_status_prop = root_layout.property('timer_status')
        self.threads = {}
        self.killswitches = {}
        self.driver = None                                      #type: ignore
        self.driver_status = ''
        self.username = ''
        self.password = ''
        self.creds_validated = False

        # driver initialization should only be done once
        self.init_driver()
        
    # --------------------------- Thread Management ---------------------------
    def schedule_task(self):
        """
        Public endpoint for credentials validation and startup of initial
        timer thread.
        
        Args:
          callback: function that is called either when credentials file cannot
            be found or when the login page denies login
        """
        
        # assertion to help with Pylance type narrowing
        assert self.root_layout.target_date is not None

        # calculate unrefined date for when we must act to book the spot
        delta = datetime.timedelta(3, 0, 0, 0)
        self.action_date = self.root_layout.target_date - delta

        # format strings we'll use to select target date
        target_date = self.root_layout.target_date
        day_name = config.giorno[target_date.weekday()].lower()[:3] + ' '
        month_name = ' ' + config.mese[target_date.month].lower()[:3]
        day_number = target_date.day
        self.target_date = (day_name, month_name, day_number)
        logger.debug(f'self.target_date is {self.target_date}')

        # verify credentials if needed; otherwise start clock
        if self.creds_validated:
            self.start_thread('timer')
        else:
            self.update_label('[color=FFFF00]'
                                'Controllo credenziali...[/color]')
            self.start_thread('creds_check')


    def unschedule_task(self):
        """ Abort scheduled task by signaling all threads to exit """

        killed_threads = 0
        for name in self.threads.keys():
            if self.killswitches[name] == False:
                self.killswitches[name] = True
                killed_threads += 1

        logger.debug(f'terminated {killed_threads} threads')

        if self.driver is not None:
            try: #temp fix
                last_page = self.driver.current_url
            except MaxRetryError:
                last_page = 'err: failed to get last page'
            self.stop_driver()
            logger.debug('terminated driver which had status:')
            logger.debug(f'\t{self.driver_status}')
            logger.debug('and was at page:')
            logger.debug(f'\t{last_page}')

    def start_thread(self, name):
        """ Internal method that registers new thread and its killswitch """

        # Failsafe: if thread with this name exists, don't spawn it again
        thread = self.threads.get(name, None)
        if thread is not None and thread.is_alive():
            logger.error(f'{name} thread already exists!')
            return
        
        try:
            target_fn = getattr(self, name + '_th')
        except AttributeError:
            logger.error(f"you forgot to implement {name+'_th'}, you imbecile")
            return

        self.killswitches[name] = False
        self.threads[name] = threading.Thread(target=target_fn, daemon=True)
        self.threads[name].start()

    def stop_thread(self, name):
        """ Internal method for graceful termination of target thread """

        if not self.threads.get(name, False):
            logger.error(f"tried to stop thread {name}, but it doesn't exist")
            return
        
        self.killswitches[name] = True


    #--------------------------- Threaded functions ---------------------------
    def creds_check_th(self):
        """ Validate credentials without hanging main Kivy app """
        logger.debug('creds_check_th started')

        self.start_driver()
        try:
            self.get_to_target_page()
        except FileNotFoundError:
            logger.info('credentials file does not exist')
            Clock.schedule_once(self.root_layout.toggle_creds_menu)
        except ErrWrongCredentials:
            logger.warning('login unsuccessful')
            Clock.schedule_once(self.root_layout.toggle_creds_menu)
        except TimeoutException:
            logger.error('WebDriverWait timed out. last status: ')
            logger.error(f'\t{self.driver_status}')
        except:
            logger.error('something went wrong when driving. last status: ')
            logger.error(f'\t{self.driver_status}')
        finally:
            self.stop_driver()

        # register thread termination with killswitch system
        self.stop_thread('creds_check')
        while True:      # left in for now but logically should be superfluous
            if self.killswitches['creds_check']:
                logger.debug('creds_check_th terminating')
                return

    def get_to_target_page_th(self):
        """ Wrapper to thread control of driver: get to second last page """
        logger.debug('get_to_target_page_th started')

        try:
            self.get_to_target_page()
        except (FileNotFoundError, ErrWrongCredentials) as e:
            err_str = 'creds error even though they were verified'
            logger.error(err_str)
            raise Exception(err_str)
        except TimeoutException:
            logger.error('WebDriverWait timed out. last status: ')
            logger.error(f'\t{self.driver_status}')
        except:
            logger.error('something went wrong when driving. last status: ')
            logger.error(f'\t{self.driver_status}')

        # register thread termination with killswitch system
        self.stop_thread('get_to_target_page')
        while True:
            if self.killswitches['get_to_target_page_th']:
                logger.debug('get_to_target_page_th terminating')
                return
    
    def timer_th(self):
        """ Main timekeeping func that will spawn other threads in due time """
        logger.debug('timer_th started')
        stage = 0

        # TODO: start sampling network delay to refine action date
        #self.start_thread('telemetry')
        
        while True:
            # check if thread should die
            if self.killswitches['timer']:
                logger.debug('timer_th terminating')
                return
            
            # calculate time delta every .5 seconds or so
            now = datetime.datetime.now()
            time_delta: datetime.timedelta = self.action_date - now
            seconds_to_action = time_delta.total_seconds()

            # craft and update label string
            raw_str: str = time_delta.__str__()
            raw_str = raw_str.replace('days', 'giorni')
            timer_str = raw_str.split('.')[0]
            self.update_label(timer_str)

            # when we're close, prepare by getting to target page
            if seconds_to_action < 2*60 and stage < 1:
                stage = 1
                self.start_driver()
                self.start_thread('get_to_target_page')

            # when we're closer, get a more resolute timer
            if seconds_to_action <= 30 and stage > 0:
                self.start_thread('countdown')

            # when we're there, have one last update and prepare to exit
            if seconds_to_action < 1:
                timer_str = "[b][color=00FF00]00:00:00[/color][/b]"
                self.update_label(timer_str)

                if self.threads.get('countdown', False):
                    self.stop_thread('countdown')
                self.stop_thread('timer')

            # don't hog the CPU
            time.sleep(0.5)

    def telemetry_th(self):
        """ Determine target server clock bias and network latency """
        logger.debug('telemetry thread started')

        # TODO automatically determine server clock bias
        # TODO get more sophisticated analysis of network latency

        # for now, we'll take the lowest round-trip time, divide it by half,
        # then subtract 1ms from it for good measure.
        # to get latency, make a mock XHR

        while True:
            # check if thread should die
            if self.killswitches['telemetry']:
                logger.debug('telemetry thread terminating')
                return
            
            # TODO refresh page (or use other strat) to prevent auto-logout

    def countdown_th(self):
        # use javascript to select correct button
        script = """ff(document.querySelector('li[i="CGUR"]'))"""
        #script = """ff(document.querySelector('li[i="CGD"]'))"""
        self.driver.execute_script(script)

        while True:
            # check if thread should die
            if self.killswitches['countdown']:
                logger.debug('countdown thread terminating')
                return
            
            # TODO adapt time thresholds based on telemetry data
            now = datetime.datetime.now()
            seconds_to_target = (self.action_date - now).total_seconds()

            if seconds_to_target <= 0.3:
                self.book_day(now.hour, now.minute, now.second,
                              now.microsecond)

            if seconds_to_target <= -0.3:
                self.stop_thread('countdown')


    # ------------------------ ChromeDriver operations ------------------------
    def init_driver(self):
        """ Configure the webdriver instance, check and get credentials """
        
        
        
        self.chrome_options = Options()
        self.chrome_options.add_argument(
            f'--executable_path={config.driver_path}')
        
        logger.debug('driver initialized')

    def start_driver(self):
        """Instance WebDriver, read credentials from file"""
        with open(creds_path, 'r') as f:
            self.username = f.readline()
            self.password = f.readline()
        
        if self.driver is not None:
            logger.error('attempt to start chromedriver but instance exists')
            return
        
        if self.chrome_options is None:
            logger.error('attempt to start chromedriver before init')
            return

        self.driver = WebDriver(self.chrome_options)
        logger.debug('driver started')

    def stop_driver(self):
        if self.driver is not None:
            self.driver.quit()
            self.driver = None                                  #type: ignore
            logger.debug('driver successfully stopped')
        else:
            logger.warning('attempt to stop driver but instance is None')

    def get_to_target_page(self):
        """Use ChromeDriver to get to the second last page.
        
        Args:
          creds_check: if True, stop after login to confirm credentials are
            correct; if False, proceed to book the day.
        """
        # TODO: make all xpaths and such centralized in antorest.config
        err_div_xpath = "//div[@title='sslvpn_login_permission_denied']"
        throttle_h2_xpath = "//h2[@id='sslvpn_logindisable_errmsg']"
        button_xpath = "//a[contains(text(), 'Log in Anyway')]"
        totem_xpath = "//div[@class='card-header']"
        
        driver = self.driver
        driver.get(login_page)

        # attempt login; try again if timeoutexception (assuming throttled)
        retry = lambda dt: self.start_thread('creds_check')
        try:
            form_lmnt = WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'wide-inputs')))
        except TimeoutException:
            Clock.schedule_once(retry, 3)
            return

        button_lmnt = driver.find_element(By.ID, 'login_button')
        
        input_fields = form_lmnt.find_elements(By.TAG_NAME, 'input')
        input_fields[0].send_keys(self.username.strip())
        input_fields[1].send_keys(self.password.strip())
        button_lmnt.click()
        self.driver_status = 'submitted login'

        # detect outcome of login
        login_confimation_required = False
        outcome_lmnt = WebDriverWait(driver, 5).until(
            login_outcome_is_known([err_div_xpath, throttle_h2_xpath,
                                    button_xpath, totem_xpath]))
        if 'permission_denied' in outcome_lmnt.get_attribute('title'):
            raise ErrWrongCredentials()
        elif 'logindisable' in outcome_lmnt.get_attribute('id'):
            Clock.schedule_once(retry, 60)
            return
        elif 'Anyway' in outcome_lmnt.text:
            login_confimation_required = True
        elif 'TOTEM' in outcome_lmnt.text:
            self.driver_status = 'login confirmation not requested'
        else:
            logger.critical('unexpected outcome from login attempt')
            return
        
        # if no error, only proceed if we weren't just checking creds
        # TODO: make behavior explicit by passed parameter
        if not self.creds_validated:
            self.creds_validated = True
            logger.info('credentials check successful')
            self.update_label('[b][color=00FF00]Credenziali corrette'
                                '[/color][/b]')
            time.sleep(3)
            self.start_thread('timer')
            return

        # enter totem
        if login_confimation_required:
            outcome_lmnt.click()
            self.driver_status = 'confirmed login'

        button_lmnt = WebDriverWait(driver, 20).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, 'card-header'))
            )[0]
        button_lmnt.click()
        self.driver_status = 'entered totem'

        # change tabs!!!
        WebDriverWait(driver, 10).until(EC.number_of_windows_to_be(2))
        new_tab = driver.window_handles[-1]
        driver.switch_to.window(new_tab)

        # navigate to date selection page
        button_lmnt = WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.ID, 'b1')))
        button_lmnt.click()
        self.driver_status = 'entered richieste'

        button_lmnt = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, 'b1')))
        button_lmnt.click()
        self.driver_status = 'entered prossimi 210 giorni'

        # select correct day
        #xpath = f'//div[@class="HDT"][contains(., "{day}")]'\ # sundays
        day, mon, num = self.target_date
        div_class = 'WDT'
        if day == 'dom':
            div_class = 'HDT'
        logger.debug('self.target_date:')
        logger.debug(f'\t{self.target_date}')
        logger.debug(f'\tusing div_class {div_class}')
        xpath = f'//div[@class="{div_class}"][contains(., "{day}")]'\
              +f'[contains(., "{mon}")][.//span[contains(text(), "{num}")]]'
        day_lmnt = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, xpath)))
        day_lmnt.click()
        self.driver_status = 'entered correct day'

        # click on pointless button
        xpath = f'//div[@id="b1"]'
        button_lmnt = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, xpath)))
        button_lmnt.click()
        self.driver_status = 'clicked on pointless button'
        logger.info('got to target page')

    def book_day(self, hour, minute, second, microsecond):        
        # run confirmation function
        #self.driver.execute_script('clk(16)')
        script = """var callback = arguments[arguments.length - 1];
if (typeof window.reqCounter === 'undefined'){
	window.reqCounter = 1;
}
else {
	window.reqCounter++;
}

callback(window.reqCounter);
clk(16);"""

        counter = self.driver.execute_async_script(script)
        logger.info(f'request {counter} at '\
                    f'{hour}:{minute}:{second}.{microsecond}')


    # ----------------------------- Utils and GUI -----------------------------
    def update_label(self, status_str):
        """ Update text of Kivy label by means of passed property """
        update_status = \
            lambda dt: self.task_status_prop.set(self.root_layout, status_str)
        Clock.schedule_once(update_status)


    # Synchornize system clock against NTP server
    def synchronize_system_clock(self):
        # TODO
        pass


class login_outcome_is_known(object):
    """Custom ExpectedCondition to handle different outcomes when logging in"""
    def __init__(self, xpaths: list[str]):
        self.xpaths = xpaths

    def __call__(self, driver):
        for xpath in self.xpaths:
            try:
                element = driver.find_element(By.XPATH, xpath)
                if element:
                    return element
            except:
                pass
        return False


class ErrWrongCredentials(Exception):
    """Raised by Controller.get_to_target_page() when login is unsuccessful"""


# ================================= Functions =================================
def download_chromedriver(dir_path: str, prop, dispatcher) -> str | None:
    """
    Downloads the latest stable version of ChromeDriver automatically.

    Goes to the dispatch page `https://googlechromelabs.github.io/chrome-for-\
    testing/known-good-versions-with-downloads.json` and downloads the latest
    stable version of ChromeDriver obtained by parsing the official page
    `https://googlechromelabs.github.io/chrome-for-testing/`.

    Parameters
    ----------
    dir_path : str
        The absolute path to the directory that the zipped driver will be
        downloaded to and extracted in (under its own subdir).

    prop : StringProperty
        The Kivy Property that stores the text to be displayed on the GUI.

    dispatcher : EventDispatcher instance
        This parameter will be passed as argument to Kivy property methods
        such as `set`: it should be the instance of whatever `EventDispatcher`-
        derived object possesses the property.

    Returns
    -------
    str
        The absolute path to the downloaded chromedriver.exe
    None
        If the retrieval of the versions page fails (interpreted as there
        being no Internet connection)
    """

    archive_path = os.path.join(dir_path, 'chromedriver-win64.zip')
    extr_dir_path = os.path.join(dir_path, 'chromedriver-win64')
    driver_path = os.path.join(extr_dir_path, 'chromedriver.exe')
    version_file_path = os.path.join(extr_dir_path, 'version.txt')

    # lambda function we'll use to alter Kivy properties
    status_str = ''
    def helper(s): dispatcher.driver_status = s
    update_status = lambda dt: helper(status_str)

    # update status immediately for feedback
    status_str = "[color=FFD700]Controllo...[/color]"
    Clock.schedule_once(update_status)

    # check if chromedriver is installed and up to date
    version_old = None
    if os.path.isfile(driver_path):
        if os.path.isfile(version_file_path):
            with open(version_file_path, 'r') as f:
                version_old = f.readline()
                logger.debug('found existing version %s', version_old)

    # get the latest stable version, exit if no internet
    try:
        response = requests.get(driver_version_page)
    except requests.exceptions.ConnectionError:
        status_str = "[color=FF0000]Connessione Internet assente[/color]"
        Clock.schedule_once(update_status)
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    version = soup.find('code').text                  #type: ignore[assignment]
    logger.debug('found latest version %s', version)

    # if version is latest, no-op (but update status string)
    if version_old == version:
        logger.debug('versions match')

        status_str = "[color=008000]Aggiornato all'ultima versione[/color]"
        Clock.schedule_once(update_status)
        return driver_path

    # else, delete current files and download new version
    if os.path.exists(extr_dir_path):
        shutil.rmtree(extr_dir_path)
    logger.debug('updating to newer version...')
    status_str = "[color=FF8C00]Aggiornamento disponibile![/color]"
    Clock.schedule_once(update_status)

    # get download url    
    response = requests.get(driver_dl_page)
    soup = BeautifulSoup(response.text, 'html.parser')
    biglist = json.loads(soup.__str__())['versions']
    for bigdict in biglist:
        if bigdict['version'] == version:
            dictlet = bigdict['downloads']
            break
    dl_url = dictlet['chromedriver'][4]['url']
    logger.debug('downloading from %s', dl_url)

    # download
    response = requests.get(dl_url, stream=True)
    response.raise_for_status()

    with open(archive_path, 'wb') as f:
        segments = 32
        downloaded_bytes = 0
        dl_size = response.headers.get('Content-Length', None)
        
        if dl_size is None:
            dl_size = 1
            status_str = "[color=FF8C00]Download in corso...[/color]"
            logger.debug('download size was not provided')
        else:
            dl_size = int(dl_size)

        for chunk in response.iter_content(chunk_size=8192):
            if not chunk:
                break
            f.write(chunk)

            downloaded_bytes += len(chunk)
            done = int(segments * downloaded_bytes/int(dl_size))

            if dl_size != 1:
                progress_bar = f'[{'='*done}{' '*2*(segments-done)}]'
                status_str = '[color=FF8C00]' + escape_markup(progress_bar) \
                            + '[/color]'
                
            Clock.schedule_once(update_status)

    # extract
    with zipfile.ZipFile(archive_path, 'r') as zip:
        zip.extractall(dir_path)

    # clean up .zip archive and save version in version.txt
    os.remove(archive_path)

    with open(version_file_path, 'w') as f:
        f.write(version)
        logger.debug('wrote down version %s', version)

    # last status update
    status_str = "[color=008000]Aggiornato all'ultima versione[/color]"
    Clock.schedule_once(update_status)

    return driver_path


if __name__ == '__main__':
    # Configure logging for tests
    config.root_logger(True, '', False)
    config.disable_libs_logs_recursive(('selenium', 'urllib3'))

    # Paths for testing purposes
    dump_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dump_dir = os.path.join(os.path.dirname(dump_dir), 'test')

    #automatic_download_test()
    #webpage_navigation_test()          # these are now in tests.py