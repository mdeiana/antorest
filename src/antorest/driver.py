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

logger = logging.getLogger(__name__)

# ============================== Constant Values ==============================
driver_version_page = 'https://googlechromelabs.github.io/chrome-for-testing/'
driver_dl_page = 'https://googlechromelabs.github.io/chrome-for-testing/'\
                 'known-good-versions-with-downloads.json'
login_page = 'https://vpn.ctmcagliari.it:9443/remote/login?lang=en'

credentials_path = os.path.join(config.data_dir, 'credentials.txt')


# ================================== Classes ==================================
class Controller():
    """ Controller class for several routines that need to be threaded. """

    # References to Kivy objects
    root_layout = None
    task_status_prop = None

    # State to manage and terminate threads
    threads = {}
    killswitches = {}

    # ChromeDriver instance to share across all methods
    driver: WebDriver = None
    options: Options = None
    driver_status = ''

    # Network statistics
    server_clock_biases = []
    latencies = []

    # Other state
    username = None
    password = None
    target_date : tuple = None
    action_date : datetime.datetime = None
    
    def __init__(self, root_layout):
        self.root_layout = root_layout
        self.task_status_prop = root_layout.property('timer_status')
        
    # --------------------------- Thread Management ---------------------------
    def schedule_task(self):
        """ Frontend for startup of initial timer thread """
        
        # calculate unrefined date for when we must act to book the spot
        delta = datetime.timedelta(3, 0, 0, 0)
        self.action_date = self.root_layout.target_date - delta

        # format strings we'll use to select target date
        target_date: datetime.datetime = self.root_layout.target_date
        day_name = config.giorno[target_date.weekday()].lower()[:3] + ' '
        month_name = ' ' + config.mese[target_date.month].lower()[:3]
        day_number = target_date.day

        self.target_date = (day_name, month_name, day_number)

        self.init_driver()
        self.start_thread('timer')

    def unschedule_task(self):
        """ Abort scheduled task by signaling all threads to exit """

        killed_threads = 0
        for name in self.threads.keys():
            self.killswitches[name] = True
            killed_threads += 1

        logger.debug(f'terminated {killed_threads} threads')

        if self.driver is not None:
            last_page = self.driver.current_url
            self.driver.quit()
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
        self.threads[name] = threading.Thread(target=target_fn)
        self.threads[name].start()

    def stop_thread(self, name):
        """ Internal method for graceful termination of target thread """

        if not self.threads.get(name, False):
            logger.error(f"tried to stop thread {name}, but it doesn't exist")
            return
        
        self.killswitches[name] = True


    #--------------------------- Threaded functions ---------------------------
    def timer_th(self):
        """ Main timekeeping func that will spawn other threads in due time """
        logger.debug('timer_th started')

        # keep track of whether we're already running a job
        driver_running = False
        
        self.start_driver()
        try:
            self.get_to_target_page()
        except:
            logger.error('something went wrong when driving. last status: ')
            logger.error(f'\t{self.driver_status}')
            sys.exit(1)

        # start sampling network delay to refine action date
        #self.start_thread('telemetry')
        
        while True:
            # check if main thread wants to kill this subthread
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

            # when we're close, get a more frequnetly updated timer
            if not driver_running and seconds_to_action < 2*60:
                driver_running = True
                #self.stop_thread('telemetry')
                self.start_thread('countdown')

            # when we're there, have one last update and prepare to exit
            if seconds_to_action <= 0:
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
        # TODO find a better way than just sleep to ensure page is loaded
        time.sleep(5)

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
            time_delta: datetime.timedelta = self.action_date - now
            seconds_to_target = time_delta.total_seconds()

            if seconds_to_target <= 0.3:
                self.book_day(now.hour, now.minute, now.second,
                              now.microsecond)

            if seconds_to_target <= -0.3:
                self.stop_thread('countdown')


    # ------------------------ ChromeDriver operations ------------------------
    def init_driver(self):
        """ Configure the webdriver instance, get credentials """
        
        try:
            with open(credentials_path, 'r') as f:
                self.username = f.readline()
                self.password = f.readline()
        except FileNotFoundError:
            logger.critical('you forgot to prompt for credentials, you doofus')
            sys.exit(1)
        
        self.chrome_options = Options()
        self.chrome_options.add_argument(
            f'--executable_path={config.driver_path}')
        
        logger.debug('driver initialized')

    def start_driver(self):
        if self.driver is not None:
            logger.error('attempt to start chromedriver but instance exists')
            return
        
        if self.chrome_options is None:
            logger.error('attempt to start chromedriver before init')
            return

        self.driver = WebDriver(self.chrome_options)
        logger.debug('driver started')

    def get_to_target_page(self):
        """ Use ChromeDriver to get to the second last page """
        driver = self.driver
        driver.get(login_page)

        # login
        form_lmnt = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'wide-inputs')))
        button_lmnt = driver.find_element(By.ID, 'login_button')
        
        input_fields = form_lmnt.find_elements(By.TAG_NAME, 'input')
        input_fields[0].send_keys(self.username.strip())
        input_fields[1].send_keys(self.password.strip())
        button_lmnt.click()
        self.driver_status = 'submitted login'

        # confirm login if prompted
        button_xpath = '//a[contains(text(), "Log in Anyway")]'
        try:
            button_lmnt = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, button_xpath)))
            button_lmnt.click()
            self.driver_status = 'confirmed login'
        except TimeoutException:
            self.driver_status = 'login confirmation not requested'

        # enter 'totem'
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
        day, mon, num = self.target_date
        logger.debug('self.target_date:')
        logger.debug(f'\t{self.target_date}')
        #xpath = f'//div[@class="HDT"][contains(., "{day}")]'\ # sundays
        xpath = f'//div[@class="WDT"][contains(., "{day}")]'\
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

callback(window.reqCounter)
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
        pass


# ================================= Functions =================================
def download_chromedriver(dir_path: str, prop, dispatcher) -> str:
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
    update_status = lambda dt: prop.set(dispatcher, status_str)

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
    version = soup.find('code').text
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
        dl_size = int(response.headers.get('Content-Length'))

        if dl_size is None:
            dl_size = 1
            status_str = "[color=FF8C00]Download in corso...[/color]"
            logger.debug('download size was not provided')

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


# =================================== Tests ===================================

def automatic_download_test():
    test_dir = os.path.join(os.path.realpath(os.path.curdir), 'driver')
    if not os.path.exists(test_dir):
        os.mkdir(test_dir)

    logging.basicConfig(level=logging.DEBUG)

    # test automatic download
    if os.path.exists(test_dir):
        for entry in os.listdir(test_dir):
            entry_path = os.path.join(test_dir, entry)
            if os.path.isfile(entry_path):
                os.remove(entry_path)
            elif os.path.isdir(entry_path):
                shutil.rmtree(entry_path)
            logger.debug(f'removed {entry}')
    logger.info(f'driver is in: {download_chromedriver(test_dir)}')
    
    # test files exist
    logger.info(f'driver is in: {download_chromedriver(test_dir)}')
    
    # test different version
    with open(os.path.join(test_dir, 'chromedriver-win64', 'version.txt'), \
            'w') as f:
        f.write('lmao')

    logger.info(f'driver is in: {download_chromedriver(test_dir)}')


#---------------------- threaded driver controller tests ----------------------
def webpage_navigation_test():
    global Clock
    if Clock:
        del Clock

    class MockClock():
        def schedule_once(self, *args):
            pass
    
    class MockLayout():
        target_date = datetime.datetime(2025, 4, 11)
        def property(self, *args):
            pass

    Clock = MockClock()
    mock_layout = MockLayout()
    controller = Controller(mock_layout)

    controller.schedule_task()
    input()

    # don't hang any threads
    controller.unschedule_task()


if __name__ == '__main__':
    # Configure logging for tests
    config.root_logger(True, '', False)
    config.disable_libs_logs_recursive(('selenium', 'urllib3'))

    # Paths for testing purposes
    dump_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dump_dir = os.path.join(os.path.dirname(dump_dir), 'test')

    #automatic_download_test()
    webpage_navigation_test()