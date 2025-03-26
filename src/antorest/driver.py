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
from kivy.clock import Clock
from kivy.utils import escape_markup

# Selenium imports
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

if __package__ is not None:
    from . import config
else:
    dump_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dump_dir = os.path.join(os.path.dirname(dump_dir), 'test')
    import config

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
    target_date = None
    
    def __init__(self, root_layout):
        self.root_layout = root_layout
        self.task_status_prop = root_layout.property('timer_status')
        
    # --------------------------- Thread Management ---------------------------
    def schedule_task(self):
        """ Frontend for startup of initial timer thread """
        
        # calculate unrefined date for when we must act to book the spot
        delta = datetime.timedelta(3, 0, 0, 0)
        self.target_date = self.root_layout.target_date - delta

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

        # keep track of spawned subthreads to avoid logging errors
        telemetry_running = False
        driver_running = False

        while True:
            # check if main thread wants to kill this subthread
            if self.killswitches['timer']:
                logger.debug('timer_th terminating')
                return
            
            # calculate time delta every .5 seconds or so
            now = datetime.datetime.now()
            time_delta: datetime.timedelta = self.target_date - now

            # craft and update label string
            raw_str: str = time_delta.__str__()
            raw_str = raw_str.replace('days', 'giorni')
            timer_str = raw_str.split('.')[0]
            self.update_label(timer_str)

            seconds_to_target = time_delta.total_seconds()

            # when we're close, start gathering network metrics
            if not telemetry_running and seconds_to_target < 2*60*60:
                telemetry_running = True
                self.start_driver()
                self.start_thread('telemetry')

            # when we're really close, stop telemetrying and start driving
            if not driver_running and seconds_to_target < 2*60:
                self.stop_thread('telemetry')
                self.start_thread('driver')

            # when we're there, have one last update and prepare to exit
            if seconds_to_target <= 0:
                timer_str = "[b][color=00FF00]00:00:00[/color][/b]"
                self.update_label(timer_str)
                self.stop_thread('timer')

            # don't hog the CPU
            time.sleep(0.5)

    def telemetry_th(self):
        """ Determine target server clock bias and network latency """
        try:
            self.get_to_target_page()
        except:
            logger.error('something went wrong when driving. last status: ')
            logger.error(f'\t{self.driver_status}')
            sys.exit(1)

        driver = self.driver
        page = driver.current_url
        
        # TODO automatically determine server clock bias
        # TODO get more sophisticated analysis of network latency

        # for now, we'll take the lowest round-trip time, divide it by half,
        # then add 1ms for good measure.

        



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
            logger.error('attempt to init chromedriver but instance exists')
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
        except TimeoutError:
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
        xpath = '//div[@class="WDT"][contains(., "sab ")]'\
              +'[contains(., " mar")][.//span[contains(text(), "29")]]'
        day_lmnt = driver.find_element(By.XPATH, xpath)
        day_lmnt.click()
        self.driver_status = 'entered correct day'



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
        def property(self, *args):
            pass

    Clock = MockClock()
    mock_layout = MockLayout()
    controller = Controller(mock_layout)

    controller.init_driver()
    controller.start_driver()
    controller.get_to_target_page()

    # don't hang any threads
    controller.unschedule_task()


if __name__ == '__main__':
    #automatic_download_test()
    webpage_navigation_test()