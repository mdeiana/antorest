import os
import time #temp
import logging
import datetime
import threading

from antorest import antorest, config, driver

class MockRootLayout():
    def __init__(self, *args):
        delta = datetime.timedelta(3, 150, 0, 0)
        self.target_date = datetime.datetime.now() + delta
        pass

    def property(self, arg: str):
        pass

class MockController(antorest.driver.Controller):
    def __init__(self, *args):
        super().__init__(*args)
        self.creds_validated = True
        #self.target_date = ('sab', 'mar', 28)

    # schedule_task() override to manually change target date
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
        #self.target_date = (day_name, month_name, day_number)
        

        # verify credentials if needed; otherwise start clock
        if self.creds_validated:
            self.start_thread('timer')
        else:
            self.update_label('[color=FFFF00]'
                                'Controllo credenziali...[/color]')
            self.start_thread('creds_check')


def full_driving_test():
    root_layout = MockRootLayout()
    controller = MockController(root_layout)
    logging.debug('test start')

    logging.debug('calling controller.schedule_task()')
    controller.schedule_task()

    input('\n')
    controller.unschedule_task()


if __name__ == '__main__':
    # setup logging
    log_path = os.path.join(config.logs_dir, 'tests_log.txt')
    config.root_logger(debug=True, path=log_path)
    logging.info('logging setup; starting')

    libs = ("requests", "urllib3", "urllib3.connectionpool",
            "selenium.webdriver.remote.remote_connection")
    config.root_logger(debug=True, path='')
    config.disable_libs_logs(libs)
    
    #manual_driver_script_exec_test()
    full_driving_test()

    logging.info('tests finished')
else:
    print("Why the heck did you import this module?")



"""
Section to store old tests from this module that likely don't work now

def gui_init_test():
    import kivy
    class test_app():
        pass

    pass

def temp():
    libs = ("requests", "urllib3", "urllib3.connectionpool")
    config.root_logger(debug=True, path='')
    config.disable_libs_logs(libs)

    app = antorest.AntoRest()
    thread = threading.Thread(target=app.run)
    thread.start()
    logging.debug('started app thread')

    controller = app.root.controller
    driver = controller.driver
    logging.debug('got controller and driver')

    controller.init_driver()
    controller.start_driver()
    controller.get_to_target_page()
    logging.debug('got to target page')

    logging.debug('starting script execution')
    script = 'ff(document.querySelector(\'li[i="CGD"]\'))'
    driver.execute_script(script)
    logging.debug('ran ff(this)')

    script = "clk(16)"
    driver.execute_script(script)
    logging.debug('ran clk(16)')

def manual_driver_script_exec_test():
    # temp fix lmao
    action_date = datetime.datetime(2026, 3, 25, 00, 00)
    while True:
        now = datetime.datetime.now()
        time_delta: datetime.timedelta = action_date - now
        seconds_to_target = time_delta.total_seconds()
        if seconds_to_target <= 120:
            break
        time.sleep(5)
        

    logging.debug('entered temp function')
    libs = ("requests", "urllib3", "urllib3.connectionpool",
            "selenium.webdriver.remote.remote_connection")
    config.root_logger(debug=True, path='')
    config.disable_libs_logs(libs)

    root_layout = MockRootLayout()
    controller = MockController(root_layout)
    controller.action_date = action_date
    #controller.target_date = ('ven', 'mar', 27)
    #controller.action_date = datetime.datetime(2025, 12, 31, 00, 00)

    #controller.init_driver()
    controller.start_driver()
    controller.get_to_target_page()
    logging.debug('got to target page')
    
    controller.start_thread('countdown')
    logging.debug('started countdown thread')

    input('Press Enter to exit\n')
    controller.unschedule_task()

def driver_download_test_full(test_dir:str = None):
    import shutil
    logger = logging.getLogger('driver_dl')
    
    if not test_dir:
        logger.critical('download directory was not specified')
        return

    # setup directories
    driver_dir = os.path.join(test_dir, 'chromedriver-win64')
    if not os.path.exists(test_dir):
        os.mkdir(test_dir)
    if os.path.exists(driver_dir):
        shutil.rmtree(driver_dir)
        logger.debug(f'removed {os.path.split(driver_dir)[1]}')

    # test automatic download
    logger.info(f'driver is in: {driver.download_chromedriver(test_dir)}')
    
    # test when files exist
    logger.info(f'driver is in: {driver.download_chromedriver(test_dir)}')
    
    # test when version is old
    with open(os.path.join(test_dir, 'chromedriver-win64', 'version.txt'), \
            'w') as f:
        f.write('lmao')

    logger.info(f'driver is in: {driver.download_chromedriver(test_dir)}')
"""


"""
Section to store old tests that used to be in other modules so they're clean

# antorest.py
def size_test() -> Widget:
    root = BoxLayout(orientation="vertical") # will need size_hint
    insignia = Label(text="AntoRest", size_hint=[1,0.2])
    logo = Image(source=config.logo_path)

    root.add_widget(insignia)
    root.add_widget(logo)
    insignia.size_hint = [0.1, 1.1]
    insignia.size_hint = [1, 0.05]
    return root

def button_test() -> Widget:
    layout = AnchorLayout(anchor_x="center", anchor_y="top")
    button = Button(text="Download ChromeDriver",
                    size_hint_x=0.25,
                    size_hint_y=0.1)
    button.bind(on_press=lambda x:
                            driver.download_chromedriver(config.data_dir))
    layout.add_widget(button)
    return layout

    
# driver.py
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
"""

"""
Section to store old pieces of code that have been refactored but might be
needed in the future for reference

# antorest.py, RootLayout
    def build_header(self) -> BoxLayout:
        root = BoxLayout(orientation="vertical")
        insignia = Label(text="AntoRest", size_hint=[1,0.2])
        logo = Image(source=config.logo_path, fit_mode="contain")

        root.add_widget(insignia)
        root.add_widget(logo)
        return root
    
    def build_buttons(self) -> GridLayout:
        #root = GridLayout(rows=1)
        root = BoxLayout(orientation="horizontal", spacing=50)
        driver_btn = Button(text="Aggiorna ChromeDriver",
                            size_hint = [0.5, 0.5],
                            pos_hint = {'top': 0.75})
        date_btn = Button(text="Scegli la data",
                            size_hint = [0.5, 0.5],
                            pos_hint = {'top': 0.75})
        book_btn = Button(text="Prenota!",
                          size_hint = [0.5, 0.5],
                          pos_hint = {'top': 0.75})

        log_fn = lambda x: logger.debug(f'{x.text} button pressed')
        driver_btn.bind(on_press=log_fn)
        driver_btn.bind(on_press=self.update_chromedriver)
        date_btn.bind(on_press=log_fn)
        date_btn.bind(on_press=self.toggle_date_view)
        book_btn.bind(on_press=log_fn)

        root.add_widget(driver_btn)
        root.add_widget(date_btn)
        root.add_widget(book_btn)
        return root

    def build_date_view(self) -> GridLayout:
        root = BoxLayout(orientation='horizontal')
        dummy_btn = Button(text="I'm new! Yay! :D")
        dummy_btn.bind(on_press=self.toggle_date_layout)
        root.add_widget(dummy_btn)
        return root

    def build_status_lables(self) -> GridLayout:
        root = GridLayout(rows=1)
        driver_l = Label(text="[b]ChromeDriver[/b]: Non controllato",
                         markup=True)
        task_l = Label(text="Nessuna operazione programmata", markup=True)
        timer_l = Label(text="Operazione tra: ", markup=True)

        root.add_widget(driver_l)
        root.add_widget(task_l)
        root.add_widget(timer_l)
        return root


# driver.py, Controller, get_to_target_page
        dump_n = 0
        while True:
            dump_n += 1
            sel_dump_name = 'sel_dump_'+ str(dump_n) +'.html'
            rend_dump_name = 'rend_dump_'+ str(dump_n) +'.html'
            try:
                button_lmnt = WebDriverWait(driver, 20).until(
                    EC.presence_of_element_located((By.ID, 'b1')))
                button_lmnt.click()
            finally:
                with open(os.path.join(dump_dir, sel_dump_name), 'w') as f:
                    f.write(driver.page_source)
                with open(os.path.join(dump_dir, rend_dump_name), 'w') as f:
                    f.write(driver.execute_script("return "
                                        +"document.documentElement.outerHTML"))
                input()
"""